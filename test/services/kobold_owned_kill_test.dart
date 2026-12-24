// Copyright (C) 2026 Front Porch AI
// SPDX-License-Identifier: AGPL-3.0-or-later

// Stopping the app's KoboldCpp must not take down one the user started
// themselves. The kill pattern is the app's own engine path, matched
// literally at the start of the command line; the bare name "koboldcpp"
// matched every KoboldCpp on the machine. The group runs the real `pkill`
// and its matcher (`pgrep -f`, same pattern rules) against real processes.

import 'dart:convert';
import 'dart:io';

import 'package:flutter_test/flutter_test.dart';
import 'package:front_porch_ai/services/kobold_process_control.dart';
import 'package:path/path.dart' as p;

void main() {
  test('an executable\'s pattern is its full path, escaped for pkill and '
      'anchored so it must be the whole first word', () {
    final patterns = koboldOwnedPatterns(
      '/home/me/Documents/FrontPorchAI/koboldcpp_bin/koboldcpp-linux-x64-nocuda',
      isFolder: false,
    );
    expect(
      patterns.single,
      contains('koboldcpp_bin/koboldcpp-linux-x64-nocuda'),
    );
    // Never the bare name.
    expect(patterns.single, isNot('koboldcpp'));
    // A dot is a wildcard to pkill unless escaped.
    expect(koboldOwnedPatterns('/a/b.c', isFolder: false), [r'^/a/b\.c( |$)']);
    final exe = RegExp(patterns.single);
    const path =
        '/home/me/Documents/FrontPorchAI/koboldcpp_bin/koboldcpp-linux-x64-nocuda';
    expect(exe.hasMatch('$path --port 5001'), isTrue);
    expect(exe.hasMatch(path), isTrue);
    expect(exe.hasMatch('$path-old --port 5001'), isFalse);
  }, skip: Platform.isWindows ? 'pkill is not used on Windows' : false);

  test('a folder\'s pattern matches an engine started from it, and nothing '
      'that only sits beside it, uses a file in it, or is another program '
      'kept in it', () {
    final patterns = koboldOwnedPatterns('/data/koboldcpp_bin', isFolder: true);
    expect(patterns, [r'^/data/koboldcpp_bin/koboldcpp']);
    final pattern = RegExp(patterns.single);
    expect(
      pattern.hasMatch('/data/koboldcpp_bin/koboldcpp-linux-x64 --port 5001'),
      isTrue,
    );
    // A sibling folder with a longer name.
    expect(
      pattern.hasMatch('/data/koboldcpp_bin_old/koboldcpp --port 5001'),
      isFalse,
    );
    // Naming a file in the folder is not being started from it.
    expect(
      pattern.hasMatch('/usr/bin/koboldcpp --model /data/koboldcpp_bin/m.gguf'),
      isFalse,
    );
    // Something else the user keeps in that folder.
    expect(
      pattern.hasMatch('/data/koboldcpp_bin/llama-server --port 8080'),
      isFalse,
    );
    // A trailing separator on the folder changes nothing.
    expect(
      koboldOwnedPatterns('/data/koboldcpp_bin/', isFolder: true),
      patterns,
    );
  }, skip: Platform.isWindows ? 'pkill is not used on Windows' : false);

  test('a blank, relative, root or top-level path gives no pattern at all, '
      'so nothing can be matched by accident', () {
    for (final path in ['', '/', 'koboldcpp_bin', '.', '/tmp', '/usr/']) {
      expect(koboldOwnedPatterns(path, isFolder: true), isEmpty, reason: path);
      expect(koboldOwnedPatterns(path, isFolder: false), isEmpty, reason: path);
    }
  });

  group('against real processes', () {
    late Directory root;
    late Directory owned;
    final started = <Process>[];

    // A sleep length unique to this test's temp root, so a stand-in engine
    // from a concurrently running test file (CI runs --concurrency=4) is
    // never mistaken for one of this test's in a bare-name match.
    late String markerSeconds;

    Future<Set<int>> matching(String pattern) async {
      final out = await Process.run('pgrep', ['-f', pattern]);
      return (out.stdout as String)
          .split('\n')
          .where((l) => l.trim().isNotEmpty)
          .map(int.parse)
          .toSet();
    }

    /// Polls [pattern] until [test] holds for the matched pids. Process
    /// visibility is not instant: Process.start returns at fork, and under
    /// CI load the child may not have exec'd — so not yet show its real
    /// command line to pgrep — when the next line runs. That race made
    /// these tests see none of their own engines in CI while passing
    /// locally. Returns the last matched set either way, so a genuine
    /// failure still fails on the caller's expect, with the set shown.
    Future<Set<int>> matchingWhen(
      String pattern,
      bool Function(Set<int> pids) test,
    ) async {
      final deadline = DateTime.now().add(const Duration(seconds: 10));
      var pids = await matching(pattern);
      while (!test(pids) && DateTime.now().isBefore(deadline)) {
        await Future<void>.delayed(const Duration(milliseconds: 100));
        pids = await matching(pattern);
      }
      return pids;
    }

    /// A stand-in engine: a real process whose command line begins with the
    /// path it was started from, which is all the kill pattern looks at. A
    /// link to a system tool, because a script's command line begins with
    /// its interpreter. The tool is perl, not a coreutils program: Ubuntu
    /// 26.04 (the CI runner since ubuntu-latest moved) ships uutils
    /// coreutils, a multicall binary that dispatches on the name it was
    /// invoked under, so a link named koboldcpp pointing at sleep or tail
    /// exits at once as an unknown program and pgrep never sees it. Perl
    /// does not dispatch on its invocation name. Extra [args] ride along in
    /// the command line after the sleep. Returns only once pgrep can see
    /// the process under that path, so every assertion after it races
    /// nothing; a stand-in that dies first fails at once, saying how.
    Future<Process> fakeEngine(
      Directory dir, {
      List<String> args = const [],
    }) async {
      dir.createSync(recursive: true);
      final exe = Link(p.join(dir.path, 'koboldcpp'))
        ..createSync('/usr/bin/perl');
      final proc = await Process.start(exe.path, [
        '-e',
        'sleep $markerSeconds',
        ...args,
      ]);
      started.add(proc);
      int? exit;
      final err = StringBuffer();
      proc.stderr.transform(utf8.decoder).listen(err.write);
      proc.stdout.drain<void>().ignore();
      proc.exitCode.then((code) => exit = code).ignore();
      final seen = await matchingWhen(
        '^${RegExp.escape(exe.path)}( |\$)',
        (pids) => pids.contains(proc.pid) || exit != null,
      );
      expect(
        seen,
        contains(proc.pid),
        reason:
            'stand-in engine never became visible to pgrep '
            '(exit: $exit, stderr: $err)',
      );
      return proc;
    }

    setUp(() async {
      // Resolved, so every spelling below is the one a process really shows
      // (a temp folder can sit behind a symlink).
      final temp = await Directory.systemTemp.createTemp('fpai kill (test)');
      root = Directory(temp.resolveSymbolicLinksSync());
      owned = Directory(p.join(root.path, 'koboldcpp_bin'));
      markerSeconds = '${30 + root.path.hashCode.abs() % 570}';
    });

    tearDown(() async {
      for (final proc in started) {
        proc.kill(ProcessSignal.sigkill);
      }
      started.clear();
      await root.delete(recursive: true);
    });

    test('an engine the app knows through a symbolic link is found under '
        'the real path it runs from', () async {
      final mine = await fakeEngine(owned);
      final link = Link(p.join(root.path, 'linked'))..createSync(owned.path);

      final patterns = koboldOwnedPatterns(link.path, isFolder: true);
      expect(patterns, hasLength(2));
      // The spelling the app has does not appear in the process at all.
      expect(await matching(patterns.first), isEmpty);
      expect(await matching(patterns.last), contains(mine.pid));
    });

    test('stopping an engine whose executable is a link leaves other copies '
        'of the program it points at running', () async {
      // The stand-in engine IS a link to a shared system tool.
      final mine = await fakeEngine(owned);
      final exe = p.join(owned.path, 'koboldcpp');
      // Another copy of the very program the link points at.
      final unrelated = await Process.start('/usr/bin/perl', const [
        '-e',
        'sleep 30',
      ]);
      started.add(unrelated);

      final patterns = koboldOwnedPatterns(exe, isFolder: false);
      expect(patterns, everyElement(endsWith(r'/koboldcpp( |$)')));

      await terminateKoboldTree(mine, executablePath: exe, log: (_) {});

      expect(
        await matchingWhen(
          r'^/usr/bin/perl -e sleep 30$',
          (pids) => pids.contains(unrelated.pid),
        ),
        contains(unrelated.pid),
      );
      expect(
        await matchingWhen(patterns.first, (pids) => pids.isEmpty),
        isEmpty,
      );
    });

    test('cleaning up orphans stops the engine in the app\'s folder and '
        'leaves one run from elsewhere, one in a sibling folder, and one '
        'that only uses a file kept in the app\'s folder', () async {
      final mine = await fakeEngine(owned);
      final theirs = await fakeEngine(Directory(p.join(root.path, 'my tools')));
      final sibling = await fakeEngine(
        Directory(p.join(root.path, 'koboldcpp_bin_old')),
      );
      // Someone's own engine, loading a model stored in the app's folder:
      // the model path is in its command line, its own path is not the
      // app's folder.
      final model = File(p.join(owned.path, 'model.gguf'))..createSync();
      final borrower = await fakeEngine(
        Directory(p.join(root.path, 'their engine')),
        args: [model.path],
      );
      // The old pattern, the bare name, catches every one of them.
      expect(
        await matching('koboldcpp'),
        containsAll([mine.pid, theirs.pid, sibling.pid, borrower.pid]),
      );
      final log = <String>[];

      await killOrphanedKoboldProcesses(log.add, binDir: owned.path);
      await mine.exitCode.timeout(const Duration(seconds: 5));

      final left = await matching('koboldcpp');
      expect(left, isNot(contains(mine.pid)));
      expect(left, containsAll([theirs.pid, sibling.pid, borrower.pid]));
      expect(log.single, contains('Killed orphaned KoboldCPP'));
    });

    test('with no engine folder known, nothing is stopped and the log says '
        'so', () async {
      final theirs = await fakeEngine(Directory(p.join(root.path, 'my tools')));
      final log = <String>[];

      await killOrphanedKoboldProcesses(log.add, binDir: '');

      expect(await matching('koboldcpp'), contains(theirs.pid));
      expect(log.single, contains('left any other KoboldCPP alone'));
    });
  }, skip: Platform.isWindows ? 'pkill is not used on Windows' : false);
}

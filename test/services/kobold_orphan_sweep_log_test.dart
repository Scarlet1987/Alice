// Copyright (C) 2026 Front Porch AI
// SPDX-License-Identifier: AGPL-3.0-or-later

// The sweep for a KoboldCpp left behind by a previous run says it killed
// something only when it did. It used to log "Killed orphaned KoboldCPP
// processes." whatever `pkill` answered, so a KoboldCpp that was NOT the
// app's own (and was rightly left running) was reported as gone. What the
// sweep matches is pinned against real processes in
// `kobold_owned_kill_test.dart`; this is the other half of its answer.

import 'dart:convert';
import 'dart:io';

import 'package:flutter_test/flutter_test.dart';
import 'package:front_porch_ai/services/kobold_process_control.dart';
import 'package:path/path.dart' as p;

void main() {
  late Directory root;
  final started = <Process>[];

  setUp(() async {
    final temp = await Directory.systemTemp.createTemp('fpai sweep log');
    // Resolved, so the path is the one a process really shows (a temp
    // folder can sit behind a symlink).
    root = Directory(temp.resolveSymbolicLinksSync());
  });

  tearDown(() async {
    for (final proc in started) {
      proc.kill(ProcessSignal.sigkill);
    }
    started.clear();
    await root.delete(recursive: true);
  });

  test('nothing of the app\'s was running: the log says nothing was stopped, '
      'and another KoboldCpp is left alone', () async {
    final owned = Directory(p.join(root.path, 'koboldcpp_bin'))..createSync();
    final theirs = Directory(p.join(root.path, 'my tools'))..createSync();
    // Someone's own engine, run from somewhere else: a link to a system
    // tool, because a script's command line begins with its interpreter.
    // Perl, not a coreutils program: Ubuntu 26.04 (the CI runner since
    // ubuntu-latest moved) ships uutils coreutils, a multicall binary
    // that dispatches on the name it was invoked under, so a link named
    // koboldcpp pointing at sleep exits at once as an unknown program.
    final exe = Link(p.join(theirs.path, 'koboldcpp'))
      ..createSync('/usr/bin/perl');
    // A sleep length unique to this test's temp root, so a stand-in from
    // a concurrently running test file is never mistaken for this one.
    final markerSeconds = '${30 + root.path.hashCode.abs() % 570}';
    final other = await Process.start(exe.path, ['-e', 'sleep $markerSeconds']);
    started.add(other);
    int? exit;
    final err = StringBuffer();
    other.stderr.transform(utf8.decoder).listen(err.write);
    other.stdout.drain<void>().ignore();
    other.exitCode.then((code) => exit = code).ignore();
    // Process.start returns at fork; under CI load the child may not have
    // exec'd yet, so pgrep/pkill would not see its real command line.
    // Wait until it is visible under its own path before sweeping, so the
    // sweep is judged against the process it must leave alone. A stand-in
    // that dies first fails at once, saying how.
    final deadline = DateTime.now().add(const Duration(seconds: 10));
    var seen = <int>{};
    while (!seen.contains(other.pid) &&
        exit == null &&
        DateTime.now().isBefore(deadline)) {
      final out = await Process.run('pgrep', [
        '-f',
        '^${RegExp.escape(exe.path)}( |\$)',
      ]);
      seen = (out.stdout as String)
          .split('\n')
          .where((l) => l.trim().isNotEmpty)
          .map(int.parse)
          .toSet();
      if (!seen.contains(other.pid)) {
        await Future<void>.delayed(const Duration(milliseconds: 100));
      }
    }
    expect(
      seen,
      contains(other.pid),
      reason:
          'stand-in engine never became visible to pgrep '
          '(exit: $exit, stderr: $err)',
    );
    final log = <String>[];

    await killOrphanedKoboldProcesses(log.add, binDir: owned.path);

    expect(log, hasLength(1));
    expect(log.single, isNot(contains('Killed')));
    expect(log.single, contains('nothing was stopped'));
    final alive = await Process.run('kill', ['-0', '${other.pid}']);
    expect(alive.exitCode, 0, reason: 'the other KoboldCpp is still running');
  }, skip: Platform.isWindows ? 'pkill is not used on Windows' : false);
}

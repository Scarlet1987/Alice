// Copyright (C) 2026 Front Porch AI
// SPDX-License-Identifier: AGPL-3.0-or-later
//
// The expression pack generation lock, salvaged from comfy_cancel_test
// when the ComfyUI server tests were retired (the server was torn out
// Oct 19 and 'comfyui' now remaps to the native stub, so tests that
// needed a real ComfyUI queue could only fail). These three never
// needed a server: a second pack start is refused while one holds the
// lock, the lock is released when the driver throws, and cancelling
// with nothing running is a no-op.

import 'dart:async';
import 'dart:io';

import 'package:flutter_test/flutter_test.dart';

import 'package:front_porch_ai/services/image_gen_service.dart';
import 'package:front_porch_ai/services/storage_service.dart';

void main() {
  late Directory dir;
  late ImageGenService image;

  setUp(() {
    dir = Directory.systemTemp.createTempSync('expression-pack-lock');
    addTearDown(() => dir.deleteSync(recursive: true));
    image = ImageGenService(StorageService.sandbox(dir.path));
  });

  group('an expression pack flight', () {
    test('a second start is refused and its driver never runs', () async {
      final gate = Completer<void>();
      var secondRan = false;
      final first = image.startExpressionPack(['a'], (_) async {
        await gate.future;
        return ['a'];
      });
      final second = await image.startExpressionPack(['b'], (_) async {
        secondRan = true;
        return ['b'];
      });
      gate.complete();

      expect(second, isNull);
      expect(secondRan, isFalse);
      expect(await first, ['a']);
    });

    test('lets go of the lock when its driver throws', () async {
      await expectLater(
        image.startExpressionPack(['a'], (_) async => throw StateError('x')),
        throwsStateError,
      );
      expect(image.isGenerating, isFalse);
    });
  });

  test('cancelling with nothing running does nothing', () async {
    await image.cancelJob();
    expect(image.isGenerating, isFalse);
  });
}

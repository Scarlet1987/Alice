// Copyright (C) 2026 Front Porch AI
// SPDX-License-Identifier: AGPL-3.0-or-later
//
// KoboldCpp publishes no SHA256SUMS, so the engine download is verified
// against the SHA-256 digest GitHub computes for the release asset and
// reports in the release API metadata (`digest: "sha256:<hex>"`). These
// tests pin the reading of that field and the fail-closed verification
// against it: a matching digest passes, a mismatched or missing one
// deletes the staged file and throws.

import 'dart:io';

import 'package:crypto/crypto.dart';
import 'package:flutter_test/flutter_test.dart';
import 'package:path/path.dart' as p;

import 'package:front_porch_ai/services/backend_manager.dart';
import 'package:front_porch_ai/services/security/release_checksums.dart';

void main() {
  final body = List.filled(4096, 7);
  final hex = sha256.convert(body).toString();

  group('findGitHubAssetDigest', () {
    test('reads the digest of the named asset', () {
      expect(
        findGitHubAssetDigest([
          {'name': 'other.bin', 'digest': 'sha256:${'0' * 64}'},
          {'name': 'koboldcpp', 'digest': 'sha256:$hex'},
        ], 'koboldcpp'),
        hex,
      );
    });

    test('is null when the asset or its digest is absent', () {
      expect(findGitHubAssetDigest([], 'koboldcpp'), isNull);
      expect(
        findGitHubAssetDigest([
          {'name': 'koboldcpp'},
        ], 'koboldcpp'),
        isNull,
      );
      expect(
        findGitHubAssetDigest([
          {'name': 'koboldcpp', 'digest': null},
        ], 'koboldcpp'),
        isNull,
      );
    });

    test('is null for a malformed digest', () {
      for (final digest in [
        hex,
        'sha512:$hex',
        'sha256:not-hex',
        'sha256:${hex.substring(1)}',
        '',
      ]) {
        expect(
          findGitHubAssetDigest([
            {'name': 'koboldcpp', 'digest': digest},
          ], 'koboldcpp'),
          isNull,
          reason: digest,
        );
      }
    });
  });

  group('verifyStagedKoboldEngine against the asset digest', () {
    late Directory dir;
    late File staged;

    setUp(() {
      dir = Directory.systemTemp.createTempSync('fpai_digest_');
      staged = File(p.join(dir.path, 'koboldcpp.part'))..writeAsBytesSync(body);
    });
    tearDown(() => dir.deleteSync(recursive: true));

    test('a matching digest keeps the staged engine', () async {
      await verifyStagedKoboldEngine(
        file: staged,
        assetName: 'koboldcpp',
        sha256SumsUrl: null,
        assetDigest: hex,
      );
      expect(staged.existsSync(), isTrue);
    });

    test('a mismatched digest deletes it and throws', () async {
      await expectLater(
        verifyStagedKoboldEngine(
          file: staged,
          assetName: 'koboldcpp',
          sha256SumsUrl: null,
          assetDigest: '0' * 64,
        ),
        throwsStateError,
      );
      expect(staged.existsSync(), isFalse);
    });

    test('no digest and no checksum file deletes it and throws', () async {
      await expectLater(
        verifyStagedKoboldEngine(
          file: staged,
          assetName: 'koboldcpp',
          sha256SumsUrl: null,
        ),
        throwsStateError,
      );
      expect(staged.existsSync(), isFalse);
    });
  });
}

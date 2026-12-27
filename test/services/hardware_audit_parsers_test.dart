// Regression: an RTX 3050 tester was told no graphics card was detected.
// The startup audit never filled the GPU name on Windows (lspci-only) and
// stripped the bracketed marketing name on Linux, so setup saw
// 'Unknown GPU' even when vendor and VRAM were known.
import 'package:flutter_test/flutter_test.dart';
import 'package:front_porch_ai/services/hardware_audit_parsers.dart';

void main() {
  group('vendorFromName', () {
    test('recognises NVIDIA, AMD, and Intel family names', () {
      expect(
        HardwareAuditParsers.vendorFromName('NVIDIA GeForce RTX 3050'),
        'Nvidia',
      );
      expect(HardwareAuditParsers.vendorFromName('GeForce GTX 1660'), 'Nvidia');
      expect(HardwareAuditParsers.vendorFromName('AMD Radeon RX 580'), 'AMD');
      expect(
        HardwareAuditParsers.vendorFromName('Intel UHD Graphics'),
        'Intel',
      );
      expect(
        HardwareAuditParsers.vendorFromName('Microsoft Basic Display'),
        'Unknown',
      );
    });
  });

  group('gpuNameFromLspci', () {
    test('prefers the discrete 3D controller and its bracketed name', () {
      const lspci = '''
00:02.0 VGA compatible controller: Intel Corporation UHD Graphics 630 (rev 02)
01:00.0 3D controller: NVIDIA Corporation GA107M [GeForce RTX 3050 Mobile] (rev a1)
''';
      expect(
        HardwareAuditParsers.gpuNameFromLspci(lspci),
        'NVIDIA GeForce RTX 3050 Mobile',
      );
    });

    test('AMD bracketed name wins over the codename', () {
      const lspci =
          '05:00.0 VGA compatible controller: Advanced Micro Devices, Inc. '
          '[AMD/ATI] Ellesmere [Radeon RX 580] (rev e7)';
      expect(HardwareAuditParsers.gpuNameFromLspci(lspci), 'AMD Radeon RX 580');
    });

    test('no GPU line is Unknown GPU', () {
      expect(
        HardwareAuditParsers.gpuNameFromLspci('00:00.0 Host bridge: Intel'),
        'Unknown GPU',
      );
      expect(HardwareAuditParsers.gpuNameFromLspci(null), 'Unknown GPU');
    });
  });

  group('pickDriverDesc', () {
    test('discrete card beats the Intel iGPU regardless of order', () {
      expect(
        HardwareAuditParsers.pickDriverDesc([
          'Intel(R) UHD Graphics 630',
          'NVIDIA GeForce RTX 3050',
        ]),
        'NVIDIA GeForce RTX 3050',
      );
      expect(
        HardwareAuditParsers.pickDriverDesc(['AMD Radeon RX 6600']),
        'AMD Radeon RX 6600',
      );
      expect(HardwareAuditParsers.pickDriverDesc(['', '  ']), isNull);
    });
  });

  group('parseNvidiaSmi', () {
    test('name and VRAM of the largest card, units tolerated', () {
      final parsed = HardwareAuditParsers.parseNvidiaSmi(
        'NVIDIA GeForce RTX 3050, 6144 MiB\n',
      );
      expect(parsed.name, 'NVIDIA GeForce RTX 3050');
      expect(parsed.vramMb, 6144);
    });
  });
}

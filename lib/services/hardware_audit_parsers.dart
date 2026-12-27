// Copyright (C) 2026 Front Porch AI
// SPDX-License-Identifier: AGPL-3.0-or-later
//
// This file is part of Front Porch AI.
//
// Front Porch AI is free software: you can redistribute it and/or modify
// it under the terms of the GNU Affero General Public License as published by
// the Free Software Foundation, either version 3 of the License, or
// (at your option) any later version.
//
// Front Porch AI is distributed in the hope that it will be useful,
// but WITHOUT ANY WARRANTY; without even the implied warranty of
// MERCHANTABILITY or FITNESS FOR A PARTICULAR PURPOSE. See the
// GNU Affero General Public License for more details.
//
// You should have received a copy of the GNU Affero General Public License
// along with Front Porch AI. If not, see <https://www.gnu.org/licenses/>.

/// Pure parsers for the startup hardware audit: vendor classification and
/// GPU-name extraction from lspci, the Windows display-driver registry, and
/// nvidia-smi. Split from hardware_audit.dart so each source's spelling can
/// be tested without spawning a process.
abstract final class HardwareAuditParsers {
  /// Maps GPU text to 'Nvidia', 'AMD', 'Intel', 'Apple', or 'Unknown'.
  /// Broad substrings so a card is routed correctly even when a source
  /// gives only a family name ("GeForce RTX 3050", "Radeon RX 580").
  static String vendorFromName(String text) {
    final lower = text.toLowerCase();
    if (lower.contains('nvidia') ||
        lower.contains('geforce') ||
        lower.contains('quadro') ||
        lower.contains('rtx ') ||
        lower.contains('gtx ') ||
        lower.contains('tesla')) {
      return 'Nvidia';
    }
    if (lower.contains('amd') ||
        lower.contains('radeon') ||
        lower.contains('ati ') ||
        lower.contains('firepro') ||
        lower.contains('instinct')) {
      return 'AMD';
    }
    if (lower.contains('intel') ||
        lower.contains('iris') ||
        lower.contains('uhd') ||
        lower.contains('arc')) {
      return 'Intel';
    }
    if (lower.contains('apple')) return 'Apple';
    return 'Unknown';
  }

  /// The discrete GPU's name from raw lspci output, or 'Unknown GPU'.
  ///
  /// Prefers a '3D controller' line over 'VGA' — on hybrid laptops the 3D
  /// entry is the discrete NVIDIA/AMD card and the VGA entry is the iGPU.
  /// lspci puts the marketing name in brackets after the silicon codename
  /// ("GA107M [GeForce RTX 3050 Mobile]", "Ellesmere [Radeon RX 580]"), so
  /// a bracketed segment that names a GPU family wins over the codename;
  /// the vendor is prefixed when the bracket doesn't carry it.
  static String gpuNameFromLspci(String? output) {
    if (output == null) return 'Unknown GPU';
    String? vga;
    String? threeD;
    String? display;
    for (final line in output.split('\n')) {
      if (line.contains('3D controller')) {
        threeD ??= line;
      } else if (line.contains('VGA')) {
        vga ??= line;
      } else if (line.contains('Display controller')) {
        display ??= line;
      }
    }
    final line = threeD ?? vga ?? display;
    if (line == null) return 'Unknown GPU';
    final idx = line.indexOf(':');
    if (idx < 0) return 'Unknown GPU';
    // Drop the class label ("3D controller:") — the name starts after the
    // second colon on a normal lspci line ("01:00.0 3D controller: ...").
    var rest = line.substring(idx + 1).trim();
    final classEnd = rest.indexOf(':');
    if (classEnd >= 0) rest = rest.substring(classEnd + 1).trim();
    if (rest.isEmpty) return 'Unknown GPU';

    final vendor = vendorFromName(rest);
    for (final match in RegExp(r'\[([^\]]+)\]').allMatches(rest)) {
      final bracket = match.group(1)!.trim();
      if (vendorFromName(bracket) != 'Unknown' &&
          !bracket.toLowerCase().contains('amd/ati')) {
        return _withVendor(bracket, vendor);
      }
    }
    final cleaned = rest
        .replaceAll(RegExp(r'\[.*?\]'), '')
        .replaceAll(RegExp(r'\(rev [^)]*\)'), '')
        .replaceAll(RegExp(r'\s+'), ' ')
        .trim();
    return cleaned.isEmpty ? 'Unknown GPU' : cleaned;
  }

  static String _withVendor(String name, String vendor) {
    final lower = name.toLowerCase();
    switch (vendor) {
      case 'Nvidia':
        return lower.contains('nvidia') ? name : 'NVIDIA $name';
      case 'AMD':
        return lower.contains('amd') ? name : 'AMD $name';
      case 'Intel':
        return lower.contains('intel') ? name : 'Intel $name';
      default:
        return name;
    }
  }

  /// Picks the adapter a Windows machine actually renders on from registry
  /// DriverDesc lines: a discrete NVIDIA/AMD card beats an Intel iGPU,
  /// which beats anything else. Null when no line names an adapter.
  static String? pickDriverDesc(Iterable<String> descs) {
    String? intel;
    String? other;
    for (final raw in descs) {
      final desc = raw.trim();
      if (desc.isEmpty) continue;
      switch (vendorFromName(desc)) {
        case 'Nvidia':
        case 'AMD':
          return desc;
        case 'Intel':
          intel ??= desc;
        default:
          other ??= desc;
      }
    }
    return intel ?? other;
  }

  /// Parses `nvidia-smi --query-gpu=name,memory.total
  /// --format=csv,noheader,nounits`: the largest card's name and VRAM (MB).
  /// Tolerates a trailing MiB/MB unit on older drivers.
  static ({String name, int vramMb}) parseNvidiaSmi(String stdout) {
    var bestName = 'Unknown GPU';
    var bestVram = 0;
    for (final line in stdout.split('\n')) {
      final comma = line.indexOf(',');
      if (comma < 0) continue;
      final name = line.substring(0, comma).trim();
      if (name.isEmpty) continue;
      final digits = RegExp(r'(\d+)').firstMatch(line.substring(comma + 1));
      final vram = digits == null ? 0 : int.tryParse(digits.group(1)!) ?? 0;
      if (vram > bestVram || bestName == 'Unknown GPU') {
        bestName = name;
        if (vram > bestVram) bestVram = vram;
      }
    }
    return (name: bestName, vramMb: bestVram);
  }
}

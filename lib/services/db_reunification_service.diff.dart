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

part of 'db_reunification_service.dart';

/// Result of diffing the old stable DB against the (now-primary) beta DB.
/// Contains lists of items that exist ONLY in the old stable DB.
class ReunificationDiff {
  final List<StableOnlyCharacter> characters;
  final List<String> groups; // group names
  final List<String> personas; // persona names
  final List<String> worlds; // world names

  bool get isEmpty =>
      characters.isEmpty &&
      groups.isEmpty &&
      personas.isEmpty &&
      worlds.isEmpty;

  int get totalItems =>
      characters.length + groups.length + personas.length + worlds.length;

  ReunificationDiff({
    required this.characters,
    required this.groups,
    required this.personas,
    required this.worlds,
  });
}

/// A character found only in the stable DB (not in beta).
class StableOnlyCharacter {
  final String id;
  final String name;
  final String? imagePath;
  final int sessionCount;

  StableOnlyCharacter({
    required this.id,
    required this.name,
    this.imagePath,
    this.sessionCount = 0,
  });
}

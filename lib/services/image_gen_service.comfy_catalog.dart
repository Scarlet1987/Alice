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

part of 'image_gen_service.dart';

/// Native-backend catalog lookups kept under their Comfy-era names for
/// signature compatibility. Same library, so this extension sees the
/// class's private members. None of these are fake-pinned.
extension ImageGenComfyCatalog on ImageGenService {
  /// Native backend model discovery — lists model files from the configured
  /// model directories. Replaces the old ComfyUI /object_info discovery.
  /// [baseUrl] is ignored (kept for signature compatibility).
  Future<List<String>> fetchComfyModels(String baseUrl) =>
      _ensureNative.listModels();

  /// Model catalog from the native backend's model directories.
  /// [baseUrl] is ignored (kept for signature compatibility).
  Future<ComfyFileCatalog> fetchComfyCatalog(String baseUrl) async {
    final models = await _ensureNative.listModels();
    return ComfyFileCatalog(checkpoints: models);
  }

  /// Workflow templates do not exist in the native backend.
  /// Returns empty. [baseUrl] is ignored (kept for signature compatibility).
  Future<List<dynamic>> fetchComfyCreateTemplates(String baseUrl) async => [];

  /// LoRAs from the native backend's model directories.
  /// [baseUrl] is ignored (kept for signature compatibility).
  Future<List<LoraOption>> fetchComfyLoras(String baseUrl) async {
    final models = await _ensureNative.listModels();
    final loraFiles = models
        .where((m) => m.toLowerCase().contains('lora'))
        .toList();
    return loraFiles.map((n) => ImageModelFamily.classifyLora(n)).toList();
  }

  /// Samplers supported by the native backend.
  /// [baseUrl] is ignored (kept for signature compatibility).
  Future<List<String>> fetchComfySamplers(String baseUrl) async => const [
    'euler',
    'euler_ancestral',
    'dpmpp_2m',
    'dpmpp_sde',
    'ddim',
  ];

  /// Schedulers supported by the native backend.
  /// [baseUrl] is ignored (kept for signature compatibility).
  Future<List<String>> fetchComfySchedulers(String baseUrl) async => const [
    'normal',
    'karras',
    'exponential',
    'sgm_uniform',
  ];
}

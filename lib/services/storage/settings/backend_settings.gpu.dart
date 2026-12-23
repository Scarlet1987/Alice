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

part of 'backend_settings.dart';

/// GPU / launch-flag fields and setters for [BackendSettings]. A mixin
/// in the same library (part file), so [BackendSettings.load] and its
/// getters still see these private fields, and callers who only import
/// StorageService still see the setters as real instance members.
mixin BackendGpuFields on SettingsBase {
  bool? _useCublas;
  bool? _useVulkan;
  bool? _useRocm;
  bool _flashAttentionEnabled = true;
  bool _mlockEnabled = false; // was on everywhere; pins the model in RAM
  int _blasBatchSize = 512;
  int _gpuId = 0;
  int _gpuLayers = 0;

  /// Provided by KoboldLaunchFields, earlier in the `with` list.
  Future<void> retryRocmFlashAttention();

  Future<void> setUseCublas(bool? value) async {
    _useCublas = value;
    if (value != null) {
      await prefs?.setBool(k('use_cublas'), value);
    } else {
      await prefs?.remove(k('use_cublas'));
    }
    notify();
  }

  Future<void> setUseVulkan(bool? value) async {
    _useVulkan = value;
    if (value != null) {
      await prefs?.setBool(k('use_vulkan'), value);
    } else {
      await prefs?.remove(k('use_vulkan'));
    }
    notify();
  }

  Future<void> setUseRocm(bool? value) async {
    _useRocm = value;
    if (value != null) {
      await prefs?.setBool(k('use_rocm'), value);
    } else {
      await prefs?.remove(k('use_rocm'));
    }
    notify();
  }

  Future<void> setFlashAttentionEnabled(bool value) async {
    _flashAttentionEnabled = value;
    await prefs?.setBool(k('flash_attention_enabled'), value);
    // Switching it back on is asking ROCm to try it again.
    if (value) await retryRocmFlashAttention();
    notify();
  }

  Future<void> setMlockEnabled(bool value) async {
    _mlockEnabled = value;
    await prefs?.setBool(k('mlock_enabled'), value);
    notify();
  }

  Future<void> setBlasBatchSize(int value) async {
    _blasBatchSize = value;
    await prefs?.setInt(k('blas_batch_size'), value);
    notify();
  }

  Future<void> setGpuId(int value) async {
    _gpuId = value;
    await prefs?.setInt(k('gpu_id'), value);
    notify();
  }

  Future<void> setGpuLayers(int value) async {
    _gpuLayers = value;
    await prefs?.setInt(k('gpu_layers'), value);
    notify();
  }
}

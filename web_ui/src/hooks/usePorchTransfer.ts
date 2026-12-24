// Copyright (C) 2026 Front Porch AI
// SPDX-License-Identifier: AGPL-3.0-or-later
//
// .porch / .porchpack (issue #348): export the selected characters (one
// .porch, or one .porchpack for two or more) and import those files. The
// Dart relay runs the same exporter and importer as the desktop library.
// What went well is a notice; only what failed is an error.

import { useCallback, useState } from 'react';
import { api } from '../api/client';
import { downloadBlob } from '../pages/story/storyUtil';

/** What the relay reports for one imported file. */
export type PorchImportReport = {
  imported: string[];
  skipped: string[];
  refused: string[];
  chats: number;
  message: string;
};

const plural = (n: number, word: string) => `${n} ${word}${n === 1 ? '' : 's'}`;

function names(list: string[]): string {
  const shown = 8;
  if (list.length <= shown) return list.join(', ');
  return `${list.slice(0, shown).join(', ')} and ${list.length - shown} more`;
}

/** The name the browser will actually save the export under. The server
 *  names the file with readable spaces (`Front Porch characters
 *  (2).porchpack`, RFC 5987 in Content-Disposition) and Chromium keeps
 *  them, but WebKit rewrites each space in a download's suggested filename
 *  to an underscore — so the notice named a file that was never on disk.
 *  Underscore up front, as the other web downloads' safeDownloadStem names
 *  already do, and the saved file and the notice agree in every browser.
 *  The desktop save dialog keeps the spaced name. */
export function porchDownloadName(fileName: string): string {
  return fileName.replace(/[\s<>:"/\\|?*\u0000-\u001f]+/g, '_');
}

/** The desktop's words after an export: the file, and any groups left out. */
export function exportNotice(count: number, fileName: string, groupsLeftOut: number): string {
  return `Saved ${plural(count, 'character')} to ${fileName}.${groupsLeftOut > 0 ? ' Groups were left out.' : ''}`;
}

/** One summary across every file, in the desktop's words: what was imported
 *  or skipped is a notice; what was refused or failed is the error. */
export function porchOutcome(
  reports: PorchImportReport[],
  failures: string[],
): { notice: string; error: string } {
  const imported = reports.flatMap((r) => r.imported);
  const skipped = reports.flatMap((r) => r.skipped);
  const chats = reports.reduce((n, r) => n + r.chats, 0);
  const notice = [
    ...(imported.length > 0
      ? [`Imported ${plural(imported.length, 'character')}${chats > 0 ? ` with ${plural(chats, 'chat')}` : ''}.`]
      : []),
    ...(skipped.length > 0 ? [`Skipped ${skipped.length} you already have: ${names(skipped)}.`] : []),
  ].join('\n');
  const error = [...reports.flatMap((r) => r.refused), ...failures].join('\n');
  if (!notice && !error) return { notice: 'Those files held no characters.', error: '' };
  return { notice, error };
}

export function usePorchTransfer(opts: {
  reload: () => void;
  setError: (msg: string) => void;
  cancelSelecting: () => void;
}) {
  const { reload, setError, cancelSelecting } = opts;
  const [busy, setBusy] = useState(false);
  const [notice, setNotice] = useState('');

  const exportPorch = useCallback(
    async (ids: string[]) => {
      if (ids.length === 0) return;
      setBusy(true);
      setError('');
      setNotice('');
      try {
        const file = await api.postForFile('/api/porch/export', { ids }, 'characters.porch');
        const downloadName = porchDownloadName(file.fileName);
        downloadBlob(file.blob, downloadName);
        cancelSelecting();
        setNotice(
          exportNotice(
            Number(file.headers.get('X-Porch-Count') ?? ids.length),
            downloadName,
            Number(file.headers.get('X-Porch-Groups-Left-Out') ?? 0),
          ),
        );
      } catch (e) {
        setError(e instanceof Error ? e.message : 'The export didn’t finish. Try again.');
      } finally {
        setBusy(false);
      }
    },
    [cancelSelecting, setError],
  );

  const importPorch = useCallback(
    async (files: FileList | null) => {
      if (!files || files.length === 0) return;
      setBusy(true);
      setError('');
      setNotice('');
      const reports: PorchImportReport[] = [];
      const failures: string[] = [];
      for (const file of Array.from(files)) {
        try {
          reports.push(await api.upload<PorchImportReport>('/api/porch/import', file));
        } catch (e) {
          failures.push(
            e instanceof Error ? e.message : `“${file.name}” couldn’t be imported. Try again.`,
          );
        }
      }
      setBusy(false);
      if (reports.some((r) => r.imported.length > 0)) reload();
      const outcome = porchOutcome(reports, failures);
      setNotice(outcome.notice);
      setError(outcome.error);
    },
    [reload, setError],
  );

  return { busy, notice, exportPorch, importPorch };
}

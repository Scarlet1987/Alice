// Copyright (C) 2026 Front Porch AI
// SPDX-License-Identifier: AGPL-3.0-or-later
//
// The Remote access page against the payload the host actually sends.
// TunnelManager.status() (lib/services/web/tunnels/tunnel_manager.dart)
// returns port + tailscale + portForward only — the ngrok provider was
// removed 2026-10-19 (Tailscale-only). The page kept destructuring a
// `ngrok` field the host no longer sends and read `.running` off
// undefined, so every visit threw "Cannot read properties of undefined
// (reading 'running')" (Playwright sweep, CI run 51472395966).

import { act } from 'react-dom/test-utils';
import { createRoot, type Root } from 'react-dom/client';
import { createElement } from 'react';
import { afterEach, beforeEach, describe, expect, it, vi } from 'vitest';

const { get, post } = vi.hoisted(() => ({ get: vi.fn(), post: vi.fn() }));
vi.mock('../api/client', () => ({ api: { get, post }, ApiError: class extends Error {} }));

import { RemoteAccessPage } from './RemoteAccessPage';

// Byte-for-byte the shape of TunnelManager.status() with Tailscale absent.
const hostStatus = {
  port: 8081,
  tailscale: {
    installed: false,
    running: false,
    needsLogin: false,
    backendState: null,
    magicDnsName: null,
    ip: null,
    url: null,
    secure: true,
    installUrl: 'https://tailscale.com/download',
    enableHttpsUrl: 'https://login.tailscale.com/admin/dns',
    httpsState: null,
  },
  portForward: { port: 8081, hint: 'Forward external port to this host:8081.' },
};

let container: HTMLDivElement;
let root: Root;

beforeEach(() => {
  (globalThis as { IS_REACT_ACT_ENVIRONMENT?: boolean }).IS_REACT_ACT_ENVIRONMENT = true;
  container = document.createElement('div');
  document.body.appendChild(container);
  root = createRoot(container);
  get.mockReset();
  post.mockReset();
  get.mockImplementation((path: string) =>
    Promise.resolve(path === '/api/remote/status' ? hostStatus : { totpEnabled: false }),
  );
});

afterEach(() => {
  act(() => root.unmount());
  container.remove();
});

describe('the Remote access page', () => {
  it('renders Tailscale + port forwarding from the host payload, with no ngrok section', async () => {
    await act(async () => {
      root.render(createElement(RemoteAccessPage));
    });
    expect(container.textContent).toContain('Remote access');
    expect(container.textContent).toContain('Tailscale');
    expect(container.textContent).toContain('Port forwarding (advanced)');
    expect(container.textContent?.toLowerCase()).not.toContain('ngrok');
  });
});

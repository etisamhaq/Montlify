import { session } from '../services/session';

const ok = (body: any) => ({ ok: true, status: 200, json: async () => body });
const denied = () => ({ ok: false, status: 401, json: async () => ({}) });

beforeEach(() => {
  localStorage.clear();
  session.clear();
  // @ts-ignore
  global.fetch = jest.fn();
});

test('refresh uses the cookie, sends the CSRF header, and stores the access token in memory', async () => {
  localStorage.setItem('mt_session', '1');
  (global.fetch as jest.Mock).mockResolvedValueOnce(ok({ access: 'new-access' }));

  expect(await session.refresh()).toBe('new-access');
  const [url, init] = (global.fetch as jest.Mock).mock.calls[0];
  expect(url).toMatch(/\/auth\/token\/refresh\/$/);
  expect(init.credentials).toBe('include');
  expect(init.headers['X-Requested-With']).toBe('XMLHttpRequest');
  expect(init.body).toBe('{}');
  expect(session.getAccess()).toBe('new-access');
  expect(localStorage.getItem('access_token')).toBeNull();
});

test('a legacy localStorage refresh token is migrated once, then deleted', async () => {
  localStorage.setItem('refresh_token', 'legacy');
  localStorage.setItem('access_token', 'legacy-access');
  (global.fetch as jest.Mock).mockResolvedValueOnce(ok({ access: 'a1' }));

  expect(session.hasSession()).toBe(true);
  expect(await session.refresh()).toBe('a1');
  expect(JSON.parse((global.fetch as jest.Mock).mock.calls[0][1].body)).toEqual({ refresh: 'legacy' });
  expect(localStorage.getItem('refresh_token')).toBeNull();
  expect(localStorage.getItem('access_token')).toBeNull();
});

test('retries once when another tab rotated the cookie first', async () => {
  localStorage.setItem('mt_session', '1');
  (global.fetch as jest.Mock)
    .mockResolvedValueOnce(denied())
    .mockResolvedValueOnce(ok({ access: 'after-retry' }));

  expect(await session.refresh()).toBe('after-retry');
  expect(global.fetch).toHaveBeenCalledTimes(2);
});

test('a dead session is cleared', async () => {
  localStorage.setItem('mt_session', '1');
  (global.fetch as jest.Mock).mockResolvedValue(denied());

  expect(await session.refresh()).toBeNull();
  expect(session.hasSession()).toBe(false);
});

test('concurrent refreshes share one request', async () => {
  localStorage.setItem('mt_session', '1');
  (global.fetch as jest.Mock).mockResolvedValueOnce(ok({ access: 'shared' }));

  const [a, b] = await Promise.all([session.refresh(), session.refresh()]);
  expect(a).toBe('shared');
  expect(b).toBe('shared');
  expect(global.fetch).toHaveBeenCalledTimes(1);
});

test('no session means no network call', async () => {
  expect(await session.ensureAccess()).toBeNull();
  expect(global.fetch).not.toHaveBeenCalled();
});

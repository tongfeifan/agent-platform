import * as Sentry from '@sentry/react';

const MAX_TEXT = 2000;
const allowPartialSecrets = import.meta.env.DEV && import.meta.env.VITE_SENTRY_PARTIAL_SECRETS === 'true';

const asRecord = (value: unknown): Record<string, unknown> | null => {
  if (value && typeof value === 'object') return value as Record<string, unknown>;
  return null;
};

const maskDigits = (value: string, keepStart: number = 1, keepEnd: number = 1): string => {
  const str = value ?? '';
  const len = str.length;
  if (len <= keepStart + keepEnd) return '*'.repeat(Math.max(0, len));
  const start = str.slice(0, keepStart);
  const end = str.slice(len - keepEnd);
  return `${start}${'*'.repeat(len - keepStart - keepEnd)}${end}`;
};

const redact = (value: unknown, seen: WeakSet<object> = new WeakSet()): unknown => {
  const redactKey = (key: string) =>
    /(authorization|token|password|secret|verification_code|verification_token|phone|mobile|username|name)/i.test(
      key
    );

  if (typeof value === 'string') {
    return value.length > MAX_TEXT ? `${value.slice(0, MAX_TEXT)}…` : value;
  }

  if (!value || typeof value !== 'object') return value;
  if (seen.has(value as object)) return '[Circular]';
  seen.add(value as object);

  if (Array.isArray(value)) return value.slice(0, 50).map((item) => redact(item, seen));

  const obj = value as Record<string, unknown>;
  const out: Record<string, unknown> = {};
  for (const [k, v] of Object.entries(obj)) {
    if (/verification_code/i.test(k)) {
      if (typeof v === 'string') {
        // Avoid org-level scrubbing rules dropping `verification_code*` fields entirely by
        // duplicating safe metadata under an `otp` key.
        out.otp = allowPartialSecrets
          ? { masked: maskDigits(v), length: v.length }
          : { redacted: true, length: v.length };
        out[k] = '[REDACTED]';
        continue;
      }
      out.otp = { redacted: true };
      out[k] = '[REDACTED]';
      continue;
    }
    out[k] = redactKey(k) ? '[REDACTED]' : redact(v, seen);
  }
  return out;
};

const safeParseJson = (text: string): unknown => {
  try {
    return JSON.parse(text);
  } catch {
    return null;
  }
};

const getUrlString = (input: RequestInfo | URL): string | null => {
  if (typeof input === 'string') return input;
  if (input instanceof URL) return input.toString();
  const req = asRecord(input);
  if (req && typeof req.url === 'string') return req.url;
  return null;
};

const getMethod = (input: RequestInfo | URL, init?: RequestInit): string => {
  if (init?.method) return init.method.toUpperCase();
  const req = asRecord(input);
  if (req && typeof req.method === 'string') return req.method.toUpperCase();
  return 'GET';
};

const isCloudbaseAuthUrl = (url: URL): boolean => {
  // Example: https://<env>.<region>.tcb-api.tencentcloudapi.com/auth/v1/signup
  return (
    url.hostname.endsWith('tcb-api.tencentcloudapi.com') &&
    (url.pathname.startsWith('/auth/v1/') || url.pathname.includes('/auth/v1/'))
  );
};

const extractBodyPreview = (body: BodyInit | null | undefined): unknown => {
  if (!body) return undefined;
  if (typeof body === 'string') {
    const parsed = safeParseJson(body);
    return parsed ? redact(parsed) : body.slice(0, MAX_TEXT);
  }
  if (body instanceof URLSearchParams) {
    const out: Record<string, string> = {};
    for (const [k, v] of body.entries()) out[k] = /(token|password|secret|code|phone|mobile)/i.test(k) ? '[REDACTED]' : v;
    return out;
  }
  return undefined;
};

export const installCloudbaseAuthFetchBreadcrumbs = (): void => {
  const globalAny = globalThis as unknown as { fetch?: typeof fetch; __cloudbase_auth_fetch_patched?: boolean };
  if (globalAny.__cloudbase_auth_fetch_patched) return;
  if (typeof globalAny.fetch !== 'function') return;

  const originalFetch = globalAny.fetch.bind(globalThis);

  globalAny.fetch = (async (input: RequestInfo | URL, init?: RequestInit) => {
    const urlString = getUrlString(input);
    if (!urlString) return originalFetch(input, init);

    let url: URL | null = null;
    try {
      url = new URL(urlString, window.location.href);
    } catch {
      return originalFetch(input, init);
    }

    if (!isCloudbaseAuthUrl(url)) return originalFetch(input, init);

    const method = getMethod(input, init);
    const startedAt = typeof performance !== 'undefined' && performance.now ? performance.now() : Date.now();
    const requestBody = extractBodyPreview(init?.body ?? undefined);

    try {
      const response = await originalFetch(input, init);
      const endedAt = typeof performance !== 'undefined' && performance.now ? performance.now() : Date.now();

      const contentType = response.headers.get('content-type') || undefined;
      let responseBody: unknown = undefined;

      if (!response.ok) {
        try {
          const cloned = response.clone();
          const text = await cloned.text();
          const parsed = safeParseJson(text);
          responseBody = parsed ? redact(parsed) : text.slice(0, MAX_TEXT);
        } catch {
          // ignore: don't break the request flow on telemetry
        }
      }

      Sentry.addBreadcrumb({
        category: 'cloudbase.auth',
        level: response.ok ? 'info' : 'warning',
        message: `${method} ${url.pathname}`,
        data: {
          origin: url.origin,
          path: url.pathname,
          query_keys: Array.from(url.searchParams.keys()).slice(0, 20),
          status: response.status,
          ok: response.ok,
          duration_ms: Math.round(endedAt - startedAt),
          request: requestBody ? { body: requestBody } : undefined,
          response: responseBody ? { content_type: contentType, body: responseBody } : { content_type: contentType },
        },
      });

      return response;
    } catch (err) {
      Sentry.addBreadcrumb({
        category: 'cloudbase.auth',
        level: 'error',
        message: `${method} ${url.pathname} (network error)`,
        data: { origin: url.origin, path: url.pathname, query_keys: Array.from(url.searchParams.keys()).slice(0, 20) },
      });
      throw err;
    }
  }) as typeof fetch;

  globalAny.__cloudbase_auth_fetch_patched = true;
};

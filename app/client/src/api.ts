// The page's calls to the API. Every type comes from generated/schema.d.ts, generated from the committed contract
// (generated/openapi.json); the page draws what these return and decides nothing itself.
import type { components } from '../generated/schema';

export type Health = components['schemas']['Health'];

export async function health(fetcher: typeof fetch = fetch): Promise<Health | null> {
  try {
    const response = await fetcher('/healthz', { cache: 'no-store' });
    return response.ok ? ((await response.json()) as Health) : null;
  } catch {
    return null;
  }
}

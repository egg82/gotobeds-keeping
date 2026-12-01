// A fetch that answers from captured api output: each fixture holds the real status and body (see fixtures/capture.py).
type Fixture = { status: number; body: unknown };

export function answer(fixture: Fixture): Response {
  return fixture.body === null ? new Response(null, { status: fixture.status }) : new Response(JSON.stringify(fixture.body), { status: fixture.status });
}

/** Serves `routes` ("GET /api/saves" and so on) with fixtures; any other call throws, so a stray call fails the test. */
export function serving(routes: Record<string, Fixture>): typeof fetch {
  return async (input, init) => {
    const key = `${init?.method ?? 'GET'} ${String(input)}`;
    const found = routes[key];
    if (found === undefined) throw new Error(`unexpected call ${key}`);
    return answer(found);
  };
}

export const offline: typeof fetch = async () => {
  throw new TypeError('offline');
};

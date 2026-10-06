import { useCallback, useEffect, useState } from "react";

import { ApiError } from "../api/client";

interface AsyncState<T> {
  data: T | null;
  error: string | null;
  loading: boolean;
}

/** Runs `fetcher` on mount and whenever `deps` change, surfacing load failures instead of
 * leaving the page stuck on a spinner forever. */
export function useAsync<T>(fetcher: () => Promise<T>, deps: unknown[]) {
  const [state, setState] = useState<AsyncState<T>>({ data: null, error: null, loading: true });

  const load = useCallback(() => {
    setState({ data: null, error: null, loading: true });
    fetcher()
      .then((data) => setState({ data, error: null, loading: false }))
      .catch((err: unknown) =>
        setState({
          data: null,
          error: err instanceof ApiError ? err.message : "Something went wrong. Please try again.",
          loading: false,
        }),
      );
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, deps);

  useEffect(() => {
    load();
  }, [load]);

  return { ...state, reload: load };
}

import { ApiError } from "../api/client";
import { useUser } from "../api/context";

export function ErrorBanner({ error }: { error: unknown }) {
  const user = useUser();
  if (!error) {
    return null;
  }
  const message = error instanceof Error ? error.message : String(error);
  return (
    <div role="alert" className="error">
      {message}
      {error instanceof ApiError && error.signInAgain && user && (
        <>
          {" "}
          <button type="button" className="link" onClick={user.signInAgain}>
            Sign in again
          </button>
        </>
      )}
    </div>
  );
}

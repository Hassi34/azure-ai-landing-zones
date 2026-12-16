import { render } from "@testing-library/react";
import type { ReactElement } from "react";
import { MemoryRouter, Route, Routes } from "react-router";
import { ApiContext, UserContext, type SignedInUser } from "../api/context";
import type { PortalApi } from "../api/types";

export const testUser: SignedInUser = { name: "Test User", signOut: () => undefined, signInAgain: () => undefined };

/** Renders a page inside the app's providers at `path`, matched by `route`. */
export function renderPage(api: PortalApi, element: ReactElement, path = "/", route = "/", user: SignedInUser = testUser) {
  return render(
    <ApiContext.Provider value={api}>
      <UserContext.Provider value={user}>
        <MemoryRouter initialEntries={[path]}>
          <Routes>
            <Route path={route} element={element} />
            {route !== "/conversations/:conversationId" && (
              <Route path="/conversations/:conversationId" element={<p>Opened conversation</p>} />
            )}
          </Routes>
        </MemoryRouter>
      </UserContext.Provider>
    </ApiContext.Provider>,
  );
}

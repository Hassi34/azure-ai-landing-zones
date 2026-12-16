import { createContext, useContext } from "react";
import type { PortalApi } from "./types";

export interface SignedInUser {
  name: string;
  signOut(): void;
  signInAgain(): void;
}

export const ApiContext = createContext<PortalApi | null>(null);
export const UserContext = createContext<SignedInUser | null>(null);

export function useApi(): PortalApi {
  const api = useContext(ApiContext);
  if (!api) {
    throw new Error("useApi must be used inside ApiContext");
  }
  return api;
}

export function useUser(): SignedInUser | null {
  return useContext(UserContext);
}

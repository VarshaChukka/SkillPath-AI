import { render, screen } from "@testing-library/react";
import { beforeEach, expect, test } from "vitest";
import App from "../App";

beforeEach(() => {
  localStorage.clear();
});

test("unauthenticated user is redirected to login", () => {
  window.history.pushState({}, "", "/dashboard");
  render(<App />);
  expect(screen.getByRole("heading", { name: "Sign in" })).toBeInTheDocument();
});

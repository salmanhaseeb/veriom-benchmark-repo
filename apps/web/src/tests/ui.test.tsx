import { render, screen } from "@testing-library/react";
import { describe, expect, it, vi } from "vitest";

import { Button, ErrorText, Input } from "@/components/ui";

describe("Button", () => {
  it("renders its label", () => {
    render(<Button>Click me</Button>);
    expect(screen.getByRole("button", { name: "Click me" })).toBeInTheDocument();
  });

  it("respects the disabled prop", () => {
    render(<Button disabled>Click me</Button>);
    expect(screen.getByRole("button", { name: "Click me" })).toBeDisabled();
  });

  it("fires onClick handlers", async () => {
    const handleClick = vi.fn();
    render(<Button onClick={handleClick}>Click me</Button>);
    screen.getByRole("button").click();
    expect(handleClick).toHaveBeenCalledOnce();
  });
});

describe("Input", () => {
  it("renders with a placeholder", () => {
    render(<Input placeholder="Email" />);
    expect(screen.getByPlaceholderText("Email")).toBeInTheDocument();
  });
});

describe("ErrorText", () => {
  it("renders nothing when there is no message", () => {
    const { container } = render(<ErrorText>{null}</ErrorText>);
    expect(container).toBeEmptyDOMElement();
  });

  it("renders the message when provided", () => {
    render(<ErrorText>Something went wrong</ErrorText>);
    expect(screen.getByText("Something went wrong")).toBeInTheDocument();
  });
});

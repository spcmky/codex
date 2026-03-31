import { render, screen } from "@testing-library/react";
import userEvent from "@testing-library/user-event";
import { describe, it, expect, vi } from "vitest";
import QueryInput from "@/components/QueryInput";

describe("QueryInput", () => {
  it("renders the input and submit button", () => {
    render(<QueryInput onSubmit={vi.fn()} loading={false} onCancel={vi.fn()} />);
    expect(screen.getByTestId("query-input")).toBeInTheDocument();
    expect(screen.getByTestId("submit-btn")).toBeInTheDocument();
  });

  it("disables submit when input is empty", () => {
    render(<QueryInput onSubmit={vi.fn()} loading={false} onCancel={vi.fn()} />);
    expect(screen.getByTestId("submit-btn")).toBeDisabled();
  });

  it("calls onSubmit with trimmed query", async () => {
    const user = userEvent.setup();
    const onSubmit = vi.fn();
    render(<QueryInput onSubmit={onSubmit} loading={false} onCancel={vi.fn()} />);

    const input = screen.getByTestId("query-input");
    await user.type(input, "  What is AI?  ");
    await user.click(screen.getByTestId("submit-btn"));

    expect(onSubmit).toHaveBeenCalledWith("What is AI?");
  });

  it("shows cancel button when loading", () => {
    render(<QueryInput onSubmit={vi.fn()} loading={true} onCancel={vi.fn()} />);
    expect(screen.getByTestId("cancel-btn")).toBeInTheDocument();
    expect(screen.queryByTestId("submit-btn")).not.toBeInTheDocument();
  });

  it("calls onCancel when cancel button is clicked", async () => {
    const user = userEvent.setup();
    const onCancel = vi.fn();
    render(<QueryInput onSubmit={vi.fn()} loading={true} onCancel={onCancel} />);

    await user.click(screen.getByTestId("cancel-btn"));
    expect(onCancel).toHaveBeenCalled();
  });
});

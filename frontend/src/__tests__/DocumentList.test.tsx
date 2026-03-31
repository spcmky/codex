import { render, screen } from "@testing-library/react";
import userEvent from "@testing-library/user-event";
import { describe, it, expect, vi } from "vitest";
import DocumentList from "@/components/DocumentList";
import { Document } from "@/lib/types";

const MOCK_DOCS: Document[] = [
  { id: "1", name: "report.pdf", page_count: 5, chunk_count: 12 },
  { id: "2", name: "manual.pdf", page_count: 20, chunk_count: 45 },
];

describe("DocumentList", () => {
  it("shows loading skeleton", () => {
    render(<DocumentList documents={[]} loading={true} onDelete={vi.fn()} />);
    expect(screen.getByTestId("doc-list-loading")).toBeInTheDocument();
  });

  it("shows empty state when no documents", () => {
    render(<DocumentList documents={[]} loading={false} onDelete={vi.fn()} />);
    expect(screen.getByTestId("doc-list-empty")).toBeInTheDocument();
  });

  it("renders document names", () => {
    render(<DocumentList documents={MOCK_DOCS} loading={false} onDelete={vi.fn()} />);
    expect(screen.getByText("report.pdf")).toBeInTheDocument();
    expect(screen.getByText("manual.pdf")).toBeInTheDocument();
  });

  it("enables delete button on selection", async () => {
    const user = userEvent.setup();
    const onDelete = vi.fn().mockResolvedValue(undefined);
    render(<DocumentList documents={MOCK_DOCS} loading={false} onDelete={onDelete} />);

    const checkbox = screen.getByRole("checkbox", { name: /select report\.pdf/i });
    await user.click(checkbox);

    const deleteBtn = screen.getByTestId("delete-btn");
    expect(deleteBtn).toBeInTheDocument();
    await user.click(deleteBtn);

    expect(onDelete).toHaveBeenCalledWith(["1"]);
  });
});

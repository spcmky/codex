import { render, screen, fireEvent } from "@testing-library/react";
import userEvent from "@testing-library/user-event";
import { describe, it, expect, vi } from "vitest";
import DocumentUpload from "@/components/DocumentUpload";

describe("DocumentUpload", () => {
  it("renders the drop zone", () => {
    render(<DocumentUpload onUpload={vi.fn()} progress={null} />);
    expect(screen.getByText(/drag and drop a pdf/i)).toBeInTheDocument();
  });

  it("calls onUpload when a file is selected", async () => {
    const onUpload = vi.fn().mockResolvedValue(undefined);
    render(<DocumentUpload onUpload={onUpload} progress={null} />);

    const file = new File(["test"], "test.pdf", { type: "application/pdf" });
    const input = screen.getByTestId("file-input");
    await userEvent.upload(input, file);

    expect(onUpload).toHaveBeenCalledWith(file);
  });

  it("shows progress bar when uploading", () => {
    render(<DocumentUpload onUpload={vi.fn()} progress={45} />);
    expect(screen.getByText(/uploading.*45%/i)).toBeInTheDocument();
    expect(screen.getByTestId("progress-bar")).toHaveStyle({ width: "45%" });
  });

  it("calls onUpload on file drop", () => {
    const onUpload = vi.fn().mockResolvedValue(undefined);
    render(<DocumentUpload onUpload={onUpload} progress={null} />);

    const zone = screen.getByTestId("upload-zone");
    const file = new File(["test"], "test.pdf", { type: "application/pdf" });

    fireEvent.drop(zone, {
      dataTransfer: { files: [file] },
    });

    expect(onUpload).toHaveBeenCalledWith(file);
  });
});

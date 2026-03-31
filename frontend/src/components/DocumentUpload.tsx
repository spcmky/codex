"use client";

import { useCallback, useRef, useState } from "react";

interface DocumentUploadProps {
  onUpload: (file: File) => Promise<void>;
  progress: number | null;
}

export default function DocumentUpload({ onUpload, progress }: DocumentUploadProps) {
  const [dragging, setDragging] = useState(false);
  const inputRef = useRef<HTMLInputElement>(null);

  const handleDrop = useCallback(
    (e: React.DragEvent) => {
      e.preventDefault();
      setDragging(false);
      const file = e.dataTransfer.files[0];
      if (file && file.type === "application/pdf") {
        onUpload(file);
      }
    },
    [onUpload],
  );

  const handleFileSelect = useCallback(
    (e: React.ChangeEvent<HTMLInputElement>) => {
      const file = e.target.files?.[0];
      if (file) {
        onUpload(file);
      }
      if (inputRef.current) {
        inputRef.current.value = "";
      }
    },
    [onUpload],
  );

  const isUploading = progress !== null;

  return (
    <div
      data-testid="upload-zone"
      onDragOver={(e) => {
        e.preventDefault();
        setDragging(true);
      }}
      onDragLeave={() => setDragging(false)}
      onDrop={handleDrop}
      className={`relative rounded-lg border-2 border-dashed p-8 text-center transition-colors ${
        dragging
          ? "border-brand-500 bg-brand-50 dark:bg-brand-900/20"
          : "border-gray-300 dark:border-gray-600"
      } ${isUploading ? "pointer-events-none opacity-60" : "cursor-pointer hover:border-brand-400"}`}
      onClick={() => !isUploading && inputRef.current?.click()}
    >
      <input
        ref={inputRef}
        type="file"
        accept="application/pdf"
        className="hidden"
        onChange={handleFileSelect}
        data-testid="file-input"
      />

      <div className="space-y-2">
        <svg
          className="mx-auto h-10 w-10 text-gray-400"
          fill="none"
          viewBox="0 0 24 24"
          stroke="currentColor"
          strokeWidth={1.5}
        >
          <path
            strokeLinecap="round"
            strokeLinejoin="round"
            d="M12 16.5V9.75m0 0l3 3m-3-3l-3 3M6.75 19.5a4.5 4.5 0 01-1.41-8.775 5.25 5.25 0 0110.338-2.32 3.75 3.75 0 013.537 5.845A3.75 3.75 0 0117.25 19.5H6.75z"
          />
        </svg>
        <p className="text-sm text-gray-600 dark:text-gray-300">
          {isUploading
            ? `Uploading... ${progress}%`
            : "Drag and drop a PDF here, or click to browse"}
        </p>
      </div>

      {isUploading && (
        <div className="mt-4">
          <div className="h-2 w-full overflow-hidden rounded-full bg-gray-200 dark:bg-gray-700">
            <div
              className="h-full rounded-full bg-brand-500 transition-all"
              style={{ width: `${progress}%` }}
              data-testid="progress-bar"
            />
          </div>
        </div>
      )}
    </div>
  );
}

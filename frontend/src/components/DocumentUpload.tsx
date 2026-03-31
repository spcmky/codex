"use client";

import { useCallback, useRef, useState } from "react";
import { useConfig } from "@/hooks/useConfig";

interface DocumentUploadProps {
  onUpload: (file: File) => Promise<void>;
  progress: number | null;
}

export default function DocumentUpload({ onUpload, progress }: DocumentUploadProps) {
  const config = useConfig();
  const [dragging, setDragging] = useState(false);
  const [validationError, setValidationError] = useState<string | null>(null);
  const inputRef = useRef<HTMLInputElement>(null);

  const validateFile = useCallback(
    (file: File): string | null => {
      if (!config.allowed_mime_types.includes(file.type)) {
        return "Only PDF files are supported.";
      }
      const maxBytes = config.max_file_size_mb * 1024 * 1024;
      if (file.size > maxBytes) {
        return `File is too large. Maximum size is ${config.max_file_size_mb}MB.`;
      }
      return null;
    },
    [config],
  );

  const handleFile = useCallback(
    (file: File) => {
      const error = validateFile(file);
      if (error) {
        setValidationError(error);
        return;
      }
      setValidationError(null);
      onUpload(file);
    },
    [onUpload, validateFile],
  );

  const handleDrop = useCallback(
    (e: React.DragEvent) => {
      e.preventDefault();
      setDragging(false);
      const file = e.dataTransfer.files[0];
      if (file) {
        handleFile(file);
      }
    },
    [handleFile],
  );

  const handleFileSelect = useCallback(
    (e: React.ChangeEvent<HTMLInputElement>) => {
      const file = e.target.files?.[0];
      if (file) {
        handleFile(file);
      }
      if (inputRef.current) {
        inputRef.current.value = "";
      }
    },
    [handleFile],
  );

  const openFilePicker = useCallback(() => {
    if (progress === null) {
      inputRef.current?.click();
    }
  }, [progress]);

  const handleKeyDown = useCallback(
    (e: React.KeyboardEvent) => {
      if (e.key === "Enter" || e.key === " ") {
        e.preventDefault();
        openFilePicker();
      }
    },
    [openFilePicker],
  );

  const isUploading = progress !== null;

  return (
    <div>
      <div
        data-testid="upload-zone"
        role="button"
        tabIndex={0}
        onDragOver={(e) => {
          e.preventDefault();
          setDragging(true);
        }}
        onDragLeave={() => setDragging(false)}
        onDrop={handleDrop}
        onClick={openFilePicker}
        onKeyDown={handleKeyDown}
        className={`relative rounded-lg border-2 border-dashed p-8 text-center transition-colors ${
          dragging
            ? "border-brand-500 bg-brand-50 dark:bg-brand-900/20"
            : "border-gray-300 dark:border-gray-600"
        } ${isUploading ? "pointer-events-none opacity-60" : "cursor-pointer hover:border-brand-400"}`}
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

      {validationError && (
        <p
          className="mt-2 text-sm text-red-600 dark:text-red-400"
          role="alert"
          data-testid="upload-validation-error"
        >
          {validationError}
        </p>
      )}
    </div>
  );
}

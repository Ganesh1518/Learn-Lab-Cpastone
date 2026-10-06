import type { InputHTMLAttributes, ReactNode, SelectHTMLAttributes, TextareaHTMLAttributes } from "react";

interface FieldWrapperProps {
  label: string;
  htmlFor: string;
  error?: string;
  hint?: string;
  children: ReactNode;
}

function FieldWrapper({ label, htmlFor, error, hint, children }: FieldWrapperProps) {
  return (
    <div className="mb-4">
      <label htmlFor={htmlFor} className="mb-1 block text-sm font-medium text-slate-700">
        {label}
      </label>
      {children}
      {hint && !error && <p className="mt-1 text-xs text-slate-500">{hint}</p>}
      {error && (
        <p role="alert" className="mt-1 text-sm text-red-600">
          {error}
        </p>
      )}
    </div>
  );
}

const inputClass =
  "w-full rounded-md border border-slate-300 bg-white px-3 py-2 text-sm text-slate-900 focus:border-blue-500 focus:outline-none focus:ring-2 focus:ring-blue-500/30 aria-[invalid=true]:border-red-500";

interface InputFieldProps extends InputHTMLAttributes<HTMLInputElement> {
  label: string;
  error?: string;
  hint?: string;
}

export function InputField({ label, error, hint, id, className = "", ...props }: InputFieldProps) {
  return (
    <FieldWrapper label={label} htmlFor={id as string} error={error} hint={hint}>
      <input
        id={id}
        aria-invalid={error ? "true" : undefined}
        className={`${inputClass} ${className}`}
        {...props}
      />
    </FieldWrapper>
  );
}

interface TextareaFieldProps extends TextareaHTMLAttributes<HTMLTextAreaElement> {
  label: string;
  error?: string;
  hint?: string;
}

export function TextareaField({ label, error, hint, id, className = "", ...props }: TextareaFieldProps) {
  return (
    <FieldWrapper label={label} htmlFor={id as string} error={error} hint={hint}>
      <textarea
        id={id}
        aria-invalid={error ? "true" : undefined}
        className={`${inputClass} min-h-[80px] resize-vertical ${className}`}
        {...props}
      />
    </FieldWrapper>
  );
}

interface SelectFieldProps extends SelectHTMLAttributes<HTMLSelectElement> {
  label: string;
  error?: string;
  children: ReactNode;
}

export function SelectField({ label, error, id, className = "", children, ...props }: SelectFieldProps) {
  return (
    <FieldWrapper label={label} htmlFor={id as string} error={error}>
      <select id={id} className={`${inputClass} ${className}`} {...props}>
        {children}
      </select>
    </FieldWrapper>
  );
}

import { useState, type FormEvent } from "react";

import { Button } from "../../components/ui/Button";
import { InputField } from "../../components/ui/Field";

interface AddModuleFormProps {
  nextOrder: number;
  onCancel: () => void;
  onSubmit: (title: string, order: number) => Promise<void>;
}

export function AddModuleForm({ nextOrder, onCancel, onSubmit }: AddModuleFormProps) {
  const [title, setTitle] = useState("");
  const [order, setOrder] = useState(nextOrder);
  const [submitting, setSubmitting] = useState(false);

  async function handleSubmit(event: FormEvent<HTMLFormElement>) {
    event.preventDefault();
    setSubmitting(true);
    try {
      await onSubmit(title, order);
    } finally {
      setSubmitting(false);
    }
  }

  return (
    <form
      onSubmit={handleSubmit}
      className="mt-2 max-w-sm rounded-md border border-dashed border-slate-300 bg-slate-50 p-4"
    >
      <InputField
        label="Module title"
        id="module-title"
        value={title}
        onChange={(e) => setTitle(e.target.value)}
        placeholder="e.g. Functions & Scope"
      />
      <InputField
        label="Order"
        id="module-order"
        type="number"
        min={1}
        value={order}
        onChange={(e) => setOrder(Number(e.target.value))}
      />
      <div className="mt-2 flex justify-end gap-2">
        <Button type="button" variant="secondary" onClick={onCancel}>
          Cancel
        </Button>
        <Button type="submit" disabled={submitting}>
          Save module
        </Button>
      </div>
    </form>
  );
}

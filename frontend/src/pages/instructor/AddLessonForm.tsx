import { useState, type FormEvent } from "react";

import { Button } from "../../components/ui/Button";
import { InputField, TextareaField } from "../../components/ui/Field";

interface AddLessonFormProps {
  nextOrder: number;
  onCancel: () => void;
  onSubmit: (title: string, content: string, order: number) => Promise<void>;
}

export function AddLessonForm({ nextOrder, onCancel, onSubmit }: AddLessonFormProps) {
  const [title, setTitle] = useState("");
  const [content, setContent] = useState("");
  const [order, setOrder] = useState(nextOrder);
  const [submitting, setSubmitting] = useState(false);

  async function handleSubmit(event: FormEvent<HTMLFormElement>) {
    event.preventDefault();
    setSubmitting(true);
    try {
      await onSubmit(title, content, order);
    } finally {
      setSubmitting(false);
    }
  }

  return (
    <form onSubmit={handleSubmit} className="mt-2 rounded-md border border-dashed border-slate-300 bg-slate-50 p-4">
      <InputField
        label="Lesson title"
        id={`lesson-title-${nextOrder}`}
        value={title}
        onChange={(e) => setTitle(e.target.value)}
        placeholder="e.g. Your First Script"
      />
      <TextareaField
        label="Content"
        id={`lesson-content-${nextOrder}`}
        value={content}
        onChange={(e) => setContent(e.target.value)}
        placeholder="Plain text or Markdown, URLs allowed"
      />
      <InputField
        label="Order"
        id={`lesson-order-${nextOrder}`}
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
          Save lesson
        </Button>
      </div>
    </form>
  );
}

import { useState, type FormEvent } from "react";

import { Button } from "../../components/ui/Button";
import { InputField } from "../../components/ui/Field";
import type { QuestionType } from "../../types/quiz";

interface AddQuestionFormProps {
  type: QuestionType;
  order: number;
  onCancel: () => void;
  onSubmit: (text: string, options: string[] | undefined, correctAnswer: string | boolean) => Promise<void>;
}

export function AddQuestionForm({ type, order, onCancel, onSubmit }: AddQuestionFormProps) {
  const [text, setText] = useState("");
  const [options, setOptions] = useState(["", "", "", ""]);
  const [correctIndex, setCorrectIndex] = useState(0);
  const [correctBool, setCorrectBool] = useState(true);
  const [submitting, setSubmitting] = useState(false);

  async function handleSubmit(event: FormEvent<HTMLFormElement>) {
    event.preventDefault();
    setSubmitting(true);
    try {
      if (type === "MCQ") {
        await onSubmit(text, options, String.fromCharCode(65 + correctIndex));
      } else {
        await onSubmit(text, undefined, correctBool);
      }
    } finally {
      setSubmitting(false);
    }
  }

  return (
    <article className="mb-4 rounded-xl border border-slate-200 bg-white p-5 shadow-sm">
      <div className="mb-3.5 flex items-center justify-between">
        <h2 className="text-sm font-semibold">New question <span className="text-xs text-slate-500">order {order}</span></h2>
        <span className="rounded-md bg-blue-100 px-2 py-0.5 text-xs font-bold uppercase text-blue-700">{type}</span>
      </div>
      <form onSubmit={handleSubmit}>
        <InputField
          label="Question text"
          id="new-q-text"
          value={text}
          onChange={(e) => setText(e.target.value)}
          placeholder="Enter the question"
        />
        {type === "MCQ" ? (
          <div className="mb-3 grid grid-cols-2 gap-2.5">
            {options.map((opt, i) => {
              const letter = String.fromCharCode(65 + i);
              const radioId = `new-correct-${letter}`;
              return (
                <div key={i} className="flex items-center gap-2">
                  <input
                    type="radio"
                    id={radioId}
                    name="new-correct"
                    checked={correctIndex === i}
                    onChange={() => setCorrectIndex(i)}
                  />
                  <label htmlFor={radioId}>{letter}.</label>
                  <input
                    type="text"
                    value={opt}
                    onChange={(e) =>
                      setOptions((prev) => prev.map((v, idx) => (idx === i ? e.target.value : v)))
                    }
                    placeholder={`Option ${letter} text`}
                    aria-label={`Option ${letter} text`}
                    className="flex-1 rounded-md border border-slate-300 px-2 py-1.5 text-sm"
                  />
                </div>
              );
            })}
          </div>
        ) : (
          <div className="mb-3 flex gap-5">
            <label className="flex items-center gap-1.5 text-sm">
              <input type="radio" checked={correctBool} onChange={() => setCorrectBool(true)} /> True
            </label>
            <label className="flex items-center gap-1.5 text-sm">
              <input type="radio" checked={!correctBool} onChange={() => setCorrectBool(false)} /> False
            </label>
          </div>
        )}
        <div className="flex justify-end gap-2">
          <Button type="button" variant="secondary" onClick={onCancel}>
            Cancel
          </Button>
          <Button type="submit" disabled={submitting}>
            Save question
          </Button>
        </div>
      </form>
    </article>
  );
}

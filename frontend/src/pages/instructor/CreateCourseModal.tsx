import { useState, type FormEvent } from "react";

import { createCourse } from "../../api/coursesApi";
import { ApiError } from "../../api/client";
import { Button } from "../../components/ui/Button";
import { InputField, SelectField, TextareaField } from "../../components/ui/Field";
import type { Course, Difficulty } from "../../types/course";

interface CreateCourseModalProps {
  onClose: () => void;
  onCreated: (course: Course) => void;
}

export function CreateCourseModal({ onClose, onCreated }: CreateCourseModalProps) {
  const [title, setTitle] = useState("");
  const [description, setDescription] = useState("");
  const [category, setCategory] = useState("");
  const [difficulty, setDifficulty] = useState<Difficulty>("beginner");
  const [titleError, setTitleError] = useState<string | undefined>();
  const [submitting, setSubmitting] = useState(false);

  async function handleSubmit(event: FormEvent<HTMLFormElement>) {
    event.preventDefault();
    if (title.trim().length < 3) {
      setTitleError("Title must be at least 3 characters.");
      return;
    }
    setTitleError(undefined);
    setSubmitting(true);
    try {
      const course = await createCourse({ title, description, category, difficulty });
      onCreated(course);
    } catch (err) {
      if (err instanceof ApiError && err.code === "TITLE_TOO_SHORT") {
        setTitleError(err.message);
      }
    } finally {
      setSubmitting(false);
    }
  }

  return (
    <div className="fixed inset-0 z-10 flex items-center justify-center bg-slate-900/50 p-6">
      <div
        role="dialog"
        aria-modal="true"
        aria-labelledby="create-heading"
        className="w-full max-w-md rounded-xl bg-white p-7 shadow-xl"
      >
        <h2 id="create-heading" className="mb-1 text-lg font-bold">
          Create a new course
        </h2>
        <p className="mb-5 text-sm text-slate-500">
          New courses start in <strong>DRAFT</strong> state.
        </p>
        <form onSubmit={handleSubmit} noValidate>
          <InputField
            label="Title"
            id="title"
            value={title}
            onChange={(e) => setTitle(e.target.value)}
            error={titleError}
            placeholder="e.g. Intro to Python"
          />
          <TextareaField
            label="Description"
            id="description"
            value={description}
            onChange={(e) => setDescription(e.target.value)}
            placeholder="What will learners get out of this course?"
          />
          <InputField
            label="Category"
            id="category"
            value={category}
            onChange={(e) => setCategory(e.target.value)}
            placeholder="e.g. programming"
          />
          <SelectField
            label="Difficulty"
            id="difficulty"
            value={difficulty}
            onChange={(e) => setDifficulty(e.target.value as Difficulty)}
          >
            <option value="beginner">Beginner</option>
            <option value="intermediate">Intermediate</option>
            <option value="advanced">Advanced</option>
          </SelectField>
          <div className="mt-5 flex justify-end gap-2">
            <Button type="button" variant="secondary" onClick={onClose}>
              Cancel
            </Button>
            <Button type="submit" disabled={submitting}>
              {submitting ? "Creating..." : "Create course"}
            </Button>
          </div>
        </form>
      </div>
    </div>
  );
}

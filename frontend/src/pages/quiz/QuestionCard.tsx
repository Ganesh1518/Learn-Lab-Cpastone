import type { QuestionListItem } from "../../types/quiz";

export function QuestionCard({ question, index }: { question: QuestionListItem; index: number }) {
  return (
    <article className="mb-4 rounded-xl border border-slate-200 bg-white p-5 shadow-sm">
      <div className="mb-3.5 flex items-center justify-between">
        <h2 className="text-sm font-semibold">
          Question {index + 1} <span className="text-xs text-slate-500">order {question.order}</span>
        </h2>
        <span className="rounded-md bg-blue-100 px-2 py-0.5 text-xs font-bold uppercase text-blue-700">
          {question.type}
        </span>
      </div>
      <p className="mb-2 text-sm font-medium">{question.text}</p>
      {question.type === "MCQ" && question.options && (
        <div className="grid grid-cols-2 gap-2 text-sm text-slate-600">
          {question.options.map((opt, i) => (
            <div key={i}>
              {String.fromCharCode(65 + i)}. {opt}
            </div>
          ))}
        </div>
      )}
      <p className="mt-2 text-xs italic text-slate-400">
        correct_answer is never returned by this endpoint to learners.
      </p>
    </article>
  );
}

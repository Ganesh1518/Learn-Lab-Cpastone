import { useState, type FormEvent } from "react";
import { useParams } from "react-router-dom";

import { getQuiz, listAttempts, listQuestions, submitAttempt } from "../../api/quizzesApi";
import { Alert } from "../../components/ui/Alert";
import { Button } from "../../components/ui/Button";
import { Spinner } from "../../components/ui/Spinner";
import { useAsync } from "../../hooks/useAsync";
import type { AttemptListItem, AttemptResponse, QuestionListItem, Quiz } from "../../types/quiz";

interface QuizTakingData {
  quiz: Quiz;
  questions: QuestionListItem[];
  attempts: AttemptListItem[];
}

async function loadQuizTaking(quizId: string): Promise<QuizTakingData> {
  const quiz = await getQuiz(quizId);
  const { items: questions } = await listQuestions(quizId);
  const { items: attempts } = await listAttempts(quizId);
  return { quiz, questions, attempts };
}

export function QuizTakingPage() {
  const { quizId } = useParams<{ quizId: string }>();
  const { data, error, loading } = useAsync(() => loadQuizTaking(quizId ?? ""), [quizId]);
  const [answers, setAnswers] = useState<Record<string, string | boolean>>({});
  const [result, setResult] = useState<AttemptResponse | null>(null);
  const [submitError, setSubmitError] = useState<string | null>(null);

  async function handleSubmit(event: FormEvent<HTMLFormElement>) {
    event.preventDefault();
    if (!quizId) return;
    setSubmitError(null);
    try {
      const response = await submitAttempt(quizId, answers);
      setResult(response);
    } catch (err) {
      setSubmitError(err instanceof Error ? err.message : "Could not submit quiz.");
    }
  }

  if (loading) return <Spinner label="Loading quiz..." />;
  if (error) return <Alert tone="danger">{error}</Alert>;
  if (!data) return null;

  const { quiz, questions, attempts } = data;

  if (result) {
    return (
      <div className="mx-auto max-w-2xl">
        <h1 className="text-xl font-bold">{quiz.title}</h1>
        <div className="my-5 flex items-center gap-4 rounded-xl border border-green-200 bg-green-50 p-5">
          <div className="flex h-16 w-16 flex-shrink-0 items-center justify-center rounded-full bg-green-600 text-lg font-bold text-white">
            {result.score}%
          </div>
          <div>
            <h2 className="text-base font-semibold text-green-800">Quiz submitted</h2>
            <p className="text-sm text-green-700">You scored {result.score}%.</p>
          </div>
        </div>
        {questions.map((q) => {
          const wrongCorrection = result.correct_answers[q.question_id];
          return (
            <div key={q.question_id} className="mb-3 rounded-xl border border-slate-200 bg-white p-5 shadow-sm">
              <h3 className="mb-2 text-sm font-semibold">{q.text}</h3>
              {wrongCorrection !== undefined ? (
                <p className="text-sm text-red-600">
                  Your answer was incorrect. Correct answer: {String(wrongCorrection)}
                </p>
              ) : (
                <p className="text-sm text-green-600">Correct.</p>
              )}
            </div>
          );
        })}
      </div>
    );
  }

  return (
    <div className="mx-auto max-w-2xl">
      <h1 className="text-xl font-bold">{quiz.title}</h1>
      <p className="mb-5 text-sm text-slate-500">
        Answer all questions, then submit. Your score appears immediately after submission.
      </p>
      {submitError && <Alert tone="danger">{submitError}</Alert>}
      <form onSubmit={handleSubmit}>
        {questions.map((q) => (
          <fieldset key={q.question_id} className="mb-4 rounded-xl border border-slate-200 bg-white p-5 shadow-sm">
            <legend className="mb-3 text-sm font-semibold">{q.text}</legend>
            <div role="radiogroup" className="flex flex-col gap-2">
              {q.type === "MCQ" &&
                q.options?.map((opt, i) => {
                  const letter = String.fromCharCode(65 + i);
                  return (
                    <label key={letter} className="flex items-center gap-2.5 rounded-md border border-slate-300 px-3 py-2.5 text-sm">
                      <input
                        type="radio"
                        name={q.question_id}
                        value={letter}
                        onChange={() => setAnswers((prev) => ({ ...prev, [q.question_id]: letter }))}
                        required
                      />
                      {letter}. {opt}
                    </label>
                  );
                })}
              {q.type === "TRUE_FALSE" &&
                [true, false].map((value) => (
                  <label key={String(value)} className="flex items-center gap-2.5 rounded-md border border-slate-300 px-3 py-2.5 text-sm">
                    <input
                      type="radio"
                      name={q.question_id}
                      onChange={() => setAnswers((prev) => ({ ...prev, [q.question_id]: value }))}
                      required
                    />
                    {value ? "True" : "False"}
                  </label>
                ))}
            </div>
          </fieldset>
        ))}
        <div className="mb-6 flex justify-end">
          <Button type="submit">Submit quiz</Button>
        </div>
      </form>

      {attempts.length > 0 && (
        <section aria-label="Past attempts" className="rounded-xl border border-slate-200 bg-white p-5 shadow-sm">
          <h3 className="mb-2.5 text-sm font-semibold">Your past attempts</h3>
          {attempts.map((a) => (
            <div key={a.attempt_id} className="flex justify-between border-b border-slate-100 py-1.5 text-sm last:border-b-0">
              <span>{new Date(a.submitted_at).toLocaleString()}</span>
              <span className="font-bold">{a.score}%</span>
            </div>
          ))}
        </section>
      )}
    </div>
  );
}

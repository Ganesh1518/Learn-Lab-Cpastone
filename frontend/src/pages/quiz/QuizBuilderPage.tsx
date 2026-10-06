import { useState, type FormEvent } from "react";
import { useParams } from "react-router-dom";

import { getCourse } from "../../api/coursesApi";
import { addQuestion, createQuiz, getQuizByLesson, listQuestions } from "../../api/quizzesApi";
import { Alert } from "../../components/ui/Alert";
import { Button } from "../../components/ui/Button";
import { InputField } from "../../components/ui/Field";
import { Spinner } from "../../components/ui/Spinner";
import { useAsync } from "../../hooks/useAsync";
import type { Course } from "../../types/course";
import type { QuestionListItem, QuestionType, Quiz } from "../../types/quiz";
import { AddQuestionForm } from "./AddQuestionForm";
import { QuestionCard } from "./QuestionCard";

interface QuizBuilderData {
  course: Course;
  quiz: Quiz | null;
  questions: QuestionListItem[];
}

async function loadQuizBuilder(courseId: string, lessonId: string): Promise<QuizBuilderData> {
  const course = await getCourse(courseId);
  const quiz = await getQuizByLesson(lessonId).catch(() => null);
  const questions = quiz ? (await listQuestions(quiz.quiz_id)).items : [];
  return { course, quiz, questions };
}

export function QuizBuilderPage() {
  const { courseId, lessonId } = useParams<{ courseId: string; lessonId: string }>();
  const { data, error, loading, reload } = useAsync(
    () => loadQuizBuilder(courseId ?? "", lessonId ?? ""),
    [courseId, lessonId],
  );
  const [newQuizTitle, setNewQuizTitle] = useState("");
  const [addingType, setAddingType] = useState<QuestionType | null>(null);

  async function handleCreateQuiz(event: FormEvent<HTMLFormElement>) {
    event.preventDefault();
    if (!courseId || !lessonId) return;
    await createQuiz(courseId, lessonId, newQuizTitle);
    reload();
  }

  async function handleAddQuestion(
    text: string,
    options: string[] | undefined,
    correctAnswer: string | boolean,
  ) {
    if (!data?.quiz || !addingType) return;
    await addQuestion(data.quiz.quiz_id, {
      type: addingType,
      text,
      options,
      correct_answer: correctAnswer,
      order: data.questions.length + 1,
    });
    setAddingType(null);
    reload();
  }

  if (loading) return <Spinner label="Loading..." />;
  if (error) return <Alert tone="danger">{error}</Alert>;
  if (!data) return null;

  const { course, quiz, questions } = data;
  const editable = course.state === "DRAFT";

  if (!quiz) {
    return (
      <div className="mx-auto max-w-xl">
        <h1 className="mb-4 text-xl font-bold">Create Quiz</h1>
        <form onSubmit={handleCreateQuiz}>
          <InputField
            label="Quiz title"
            id="quiz-title"
            value={newQuizTitle}
            onChange={(e) => setNewQuizTitle(e.target.value)}
            placeholder="e.g. Python Basics Check"
          />
          <Button type="submit">Create quiz</Button>
        </form>
      </div>
    );
  }

  return (
    <div className="mx-auto max-w-3xl">
      <h1 className="text-xl font-bold">Quiz Builder</h1>
      <p className="mb-5 text-sm text-slate-500">{quiz.title}</p>

      {!editable && (
        <Alert tone="danger">Quiz questions cannot be edited after the course is published.</Alert>
      )}

      <div className="mb-5 flex items-center justify-between rounded-xl border border-slate-200 bg-white p-4 shadow-sm">
        <div>
          <strong>Quiz title:</strong> {quiz.title}
        </div>
        <div className="text-sm text-slate-500">{questions.length} questions</div>
      </div>

      {questions.map((q, i) => (
        <QuestionCard key={q.question_id} question={q} index={i} />
      ))}

      {editable && addingType === null && (
        <div className="mb-5 flex gap-2.5">
          <Button variant="secondary" onClick={() => setAddingType("MCQ")}>
            + Add MCQ question
          </Button>
          <Button variant="secondary" onClick={() => setAddingType("TRUE_FALSE")}>
            + Add True/False question
          </Button>
        </div>
      )}

      {editable && addingType !== null && (
        <AddQuestionForm
          type={addingType}
          order={questions.length + 1}
          onCancel={() => setAddingType(null)}
          onSubmit={handleAddQuestion}
        />
      )}
    </div>
  );
}

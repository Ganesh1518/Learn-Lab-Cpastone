import { Navigate, createBrowserRouter } from "react-router-dom";

import { AppLayout } from "../components/layout/AppLayout";
import { ProtectedRoute } from "../components/ProtectedRoute";
import { AnalyticsPage } from "../pages/analytics/AnalyticsPage";
import { CatalogPage } from "../pages/catalog/CatalogPage";
import { CourseDetailPage } from "../pages/catalog/CourseDetailPage";
import { CourseContentPage } from "../pages/instructor/CourseContentPage";
import { CourseLifecyclePage } from "../pages/instructor/CourseLifecyclePage";
import { InstructorCoursesPage } from "../pages/instructor/InstructorCoursesPage";
import { LoginPage } from "../pages/LoginPage";
import { MyCoursesPage } from "../pages/progress/MyCoursesPage";
import { QuizBuilderPage } from "../pages/quiz/QuizBuilderPage";
import { QuizTakingPage } from "../pages/quiz/QuizTakingPage";
import { RegisterPage } from "../pages/RegisterPage";

export const router = createBrowserRouter([
  {
    path: "/",
    element: <AppLayout />,
    children: [
      { index: true, element: <Navigate to="/catalog" replace /> },
      { path: "register", element: <RegisterPage /> },
      { path: "login", element: <LoginPage /> },
      { path: "catalog", element: <CatalogPage /> },
      { path: "catalog/:courseId", element: <CourseDetailPage /> },
      {
        element: <ProtectedRoute allowedRoles={["learner"]} />,
        children: [
          { path: "my-courses", element: <MyCoursesPage /> },
          { path: "quizzes/:quizId", element: <QuizTakingPage /> },
        ],
      },
      {
        element: <ProtectedRoute allowedRoles={["instructor"]} />,
        children: [
          { path: "instructor/courses", element: <InstructorCoursesPage /> },
          { path: "instructor/courses/:courseId/content", element: <CourseContentPage /> },
          { path: "instructor/courses/:courseId/lifecycle", element: <CourseLifecyclePage /> },
          {
            path: "instructor/courses/:courseId/lessons/:lessonId/quiz",
            element: <QuizBuilderPage />,
          },
        ],
      },
      {
        element: <ProtectedRoute allowedRoles={["instructor", "admin"]} />,
        children: [{ path: "analytics", element: <AnalyticsPage /> }],
      },
    ],
  },
]);

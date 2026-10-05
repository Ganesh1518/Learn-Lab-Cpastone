import { createBrowserRouter } from "react-router-dom";

/**
 * Route skeleton only — E1-S1/E1-S2/E1-S3 are API-only stories (no UI acceptance criteria).
 * Page components (CatalogPage, CourseEditorPage, etc.) are added by the groups that own them.
 */
export const router = createBrowserRouter([
  {
    path: "/",
    element: <div className="p-8 text-center text-slate-600">LearnLab</div>,
  },
]);

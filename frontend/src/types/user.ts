export type Role = "learner" | "instructor" | "admin";

export interface User {
  userId: string;
  email: string;
  name: string;
  role: Role;
}

export interface AuthenticatedSession {
  accessToken: string;
  expiresIn: number;
}

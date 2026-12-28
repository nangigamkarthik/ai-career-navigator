import type { Metadata } from "next";
import { LockKeyhole } from "lucide-react";
import Landscape from "../landscape";
import Login from "./login";
import "../register/register.css";
import "./settings.css";
import "./career.css";
import "./resumes.css";
import "./jobs.css";

export const metadata: Metadata = { title: "Sign in · Career Navigator" };

export default function LoginPage() {
  return (
    <Login
      welcome={
        <aside className="welcome">
          <div className="privacy">
            <LockKeyhole size={16} />
            Local account
          </div>
          <h2>
            Your space,
            <br />
            on this device.
          </h2>
          <p>
            Sign out when you finish on a shared computer. Your account stays on
            this installation.
          </p>
          <Landscape />
        </aside>
      }
    />
  );
}

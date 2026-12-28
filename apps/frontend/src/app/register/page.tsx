import type { Metadata } from "next";
import { LockKeyhole } from "lucide-react";
import Shell from "../shell";
import Landscape from "../landscape";
import RegistrationForm from "./form";
import "./register.css";

export const metadata: Metadata = {
  title: "Create account · Career Navigator",
  description: "Register a local Career Navigator account.",
};

export default function RegisterPage() {
  return (
    <Shell register>
      <main className="wrap signup">
        <aside className="welcome">
          <div className="privacy">
            <LockKeyhole size={16} />
            Local account
          </div>
          <h2>
            Your career data
            <br />
            stays on this device.
          </h2>
          <p>
            This account belongs to your local installation of Career Navigator.
            No email will be sent.
          </p>
          <Landscape />
        </aside>
        <div className="form-area">
          <RegistrationForm />
        </div>
      </main>
    </Shell>
  );
}

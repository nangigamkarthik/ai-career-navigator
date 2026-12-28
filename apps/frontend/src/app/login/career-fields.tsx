import { useState } from "react";
import {
  BriefcaseBusiness,
  GraduationCap,
  FolderKanban,
  Award,
  Trophy,
  Layers3,
} from "lucide-react";
import type { components } from "../../../../../packages/api-contracts/schema";

type Models = components["schemas"];
export type Profile = Models["Profile"];
export type Fact = Models["Fact"];
export type Skill = Models["Skill"];
export type Kind = Fact["collection"];

export const sections = {
  skills: ["Skills", "skill", Layers3],
  projects: ["Projects", "project", FolderKanban],
  education: ["Education", "education", GraduationCap],
  experiences: ["Experience", "experience", BriefcaseBusiness],
  certifications: ["Certifications", "certification", Award],
  achievements: ["Achievements", "achievement", Trophy],
} as const;

type Field = [
  key: string,
  title: string,
  type?: "date" | "url" | "textarea" | string[],
  optional?: boolean,
];
const description: Field = ["description", "Description", "textarea"];
const start: Field = ["start_date", "Start date", "date"];
const end: Field = ["end_date", "End date", "date", true];
const fields: Record<Kind, Field[]> = {
  skills: [
    ["skill_id", "Skill"],
    ["level", "Self-rating (1–5)"],
  ],
  projects: [
    ["name", "Project name"],
    ["status", "Project status", ["proposed", "ongoing", "completed"]],
    description,
    ["url", "Project URL", "url", true],
  ],
  education: [
    ["institution", "Institution"],
    ["qualification", "Qualification"],
    ["start_date", "Start date", "date", true],
    end,
  ],
  experiences: [
    ["employer", "Employer"],
    ["title", "Job title"],
    ["kind", "Experience type", ["internship", "job"]],
    start,
    end,
    description,
  ],
  certifications: [
    ["name", "Certificate name"],
    ["issuer", "Issuer"],
    ["awarded", "Award date", "date", true],
    ["expires", "Expiration date", "date", true],
  ],
  achievements: [
    description,
    ["occurred_on", "Achievement date", "date", true],
  ],
};

export function parseEntry(kind: Kind, form: FormData) {
  const values: Record<string, string | number | null> = {};
  for (const [key] of fields[kind]) {
    const raw = String(form.get(key) ?? "").trim();
    values[key] = !raw ? null : key === "level" ? Number(raw) : raw;
  }
  for (const [a, b] of [
    ["start_date", "end_date"],
    ["awarded", "expires"],
  ]) {
    if (values[a] && values[b] && String(values[b]) < String(values[a]))
      throw Error("End date must be on or after the start date.");
  }
  return values as Fact["data"];
}

export function EntryFields({
  kind,
  entry,
  catalog,
}: {
  kind: Kind;
  entry?: Fact;
  catalog: Skill[];
}) {
  const [term, setTerm] = useState("");
  const values: Record<string, string | number | null | undefined> =
    entry?.data ?? {};
  if (kind === "skills") {
    const matching = catalog.filter((s) =>
      [s.canonical_name, ...s.aliases].some((label) =>
        label.toLowerCase().includes(term.trim().toLowerCase()),
      ),
    );
    return (
      <>
        <label className="wide">
          Search skills
          <input
            placeholder="Try JS or PostgreSQL"
            value={term}
            onChange={(e) => setTerm(e.target.value)}
          />
        </label>
        <label>
          Skill
          <select
            key={term}
            required
            name="skill_id"
            defaultValue={term ? "" : String(values.skill_id ?? "")}
          >
            <option value="">
              {matching.length ? "Choose a skill" : "No matches"}
            </option>
            {(["technical", "soft"] as const).map((category) => (
              <optgroup
                key={category}
                label={category === "technical" ? "Technical" : "Soft skills"}
              >
                {matching
                  .filter((s) => s.category === category)
                  .map((s) => (
                    <option key={s.id} value={s.id}>
                      {s.canonical_name}
                    </option>
                  ))}
              </optgroup>
            ))}
          </select>
        </label>
        <label>
          Self-rating (1–5)
          <select name="level" defaultValue={values.level ?? ""}>
            <option value="">Unrated</option>
            {[1, 2, 3, 4, 5].map((n) => (
              <option key={n} value={n}>
                {n}
              </option>
            ))}
          </select>
        </label>
      </>
    );
  }
  const today = new Date().toISOString().slice(0, 10);
  return (
    <>
      {fields[kind].map(([key, title, type, optional]) => {
        const initial = values[key] ?? "";
        return (
          <label
            key={key}
            className={type === "textarea" || type === "url" ? "wide" : ""}
          >
            {title}
            {optional ? " (optional)" : ""}
            {Array.isArray(type) ? (
              <select name={key} defaultValue={initial || type[0]}>
                {type.map((v) => (
                  <option key={v} value={v}>
                    {v.charAt(0).toUpperCase() + v.slice(1)}
                  </option>
                ))}
              </select>
            ) : type === "textarea" ? (
              <textarea
                name={key}
                required
                rows={4}
                maxLength={4000}
                defaultValue={initial}
              />
            ) : (
              <input
                type={type ?? "text"}
                name={key}
                required={!optional}
                maxLength={type === "url" ? 2083 : 160}
                defaultValue={initial}
                max={
                  type === "date" &&
                  key !== "expires" &&
                  !(kind === "education" && key === "end_date")
                    ? today
                    : undefined
                }
              />
            )}
          </label>
        );
      })}
    </>
  );
}

export function planning(f: Fact) {
  return "status" in f.data && f.data.status === "proposed";
}

export function FactText({ fact, catalog }: { fact: Fact; catalog: Skill[] }) {
  const d = fact.data;
  if ("skill_id" in d) {
    const skill = catalog.find((s) => s.id === d.skill_id);
    return (
      <>
        <strong>{skill?.canonical_name ?? "Skill"}</strong>
        <p>
          {skill?.category === "technical" ? "Technical" : "Soft skill"}
          {d.level ? ` · Self-rated ${d.level}/5` : ""}
        </p>
      </>
    );
  }
  const title =
    "title" in d
      ? d.title + " · " + d.employer
      : "name" in d
        ? d.name
        : "qualification" in d
          ? d.qualification + " · " + d.institution
          : "Achievement";
  const info =
    "status" in d
      ? d.status
      : "issuer" in d
        ? [d.issuer, d.awarded, d.expires && "Expires " + d.expires]
            .filter(Boolean)
            .join(" · ")
        : "employer" in d
          ? d.kind + " · " + d.start_date + " – " + (d.end_date ?? "Present")
          : "institution" in d
            ? [d.start_date, d.end_date].filter(Boolean).join(" – ")
            : d.occurred_on;
  return (
    <>
      <strong>{title}</strong>
      {info && <p className="fact-meta">{info}</p>}
      {"description" in d && <p>{d.description}</p>}
      {"url" in d && d.url && <p>{d.url}</p>}
    </>
  );
}

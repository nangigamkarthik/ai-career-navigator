"use client";
import { useState } from "react";
import type { components } from "../../../../../packages/api-contracts/schema";

type Schema = components["schemas"];
type Choice = Schema["ApprovedChoice"];
type Snapshot = Schema["Version"];

function caption(v: Choice) {
  return (
    "Version " +
    v.number +
    " · " +
    new Date(v.created_at).toLocaleString() +
    " · " +
    v.id.slice(0, 8)
  );
}

export default function ApplicationResume({
  linked,
  load,
  preview,
  save,
}: {
  linked: Choice | null;
  load: (show: (options: Choice[]) => void) => void;
  preview: (id: string, show: (version: Snapshot) => void) => void;
  save: (id: string | null) => void;
}) {
  const [options, setOptions] = useState<Choice[]>();
  const [selected, setSelected] = useState(linked?.id ?? "");
  const [snapshot, setSnapshot] = useState<Snapshot>();
  const [removing, setRemoving] = useState(false);
  function close() {
    setOptions(undefined);
    setSelected(linked?.id ?? "");
    setSnapshot(undefined);
    setRemoving(false);
  }
  return (
    <section className="application-details" aria-label="Application resume">
      <h4>Resume used</h4>
      <p>{linked ? caption(linked) : "No resume linked."}</p>
      <small>
        Only versions approved for this job revision are available. Linking
        records your choice without sending a resume.
      </small>
      {removing ? (
        <>
          <p>Remove the link? The approved version will remain available.</p>
          <div className="career-actions">
            <button onClick={close}>Keep link</button>
            <button onClick={() => save(null)}>Confirm unlink</button>
          </div>
        </>
      ) : options ? (
        <>
          {options.length ? (
            <div className="track-inputs">
              <label>
                Approved resume version
                <select
                  value={selected}
                  onChange={(e) => {
                    setSelected(e.target.value);
                    setSnapshot(undefined);
                  }}
                >
                  <option value="">Choose a version</option>
                  {options.map((v) => (
                    <option key={v.id} value={v.id}>
                      {caption(v)}
                    </option>
                  ))}
                </select>
              </label>
            </div>
          ) : (
            <p>
              Compare this confirmed job with your profile and approve a resume
              version first.
            </p>
          )}
          <div className="career-actions">
            <button onClick={close}>Cancel selection</button>
            {selected && (
              <button onClick={() => preview(selected, setSnapshot)}>
                Preview selection
              </button>
            )}
            {selected && selected !== linked?.id && (
              <button className="primary" onClick={() => save(selected)}>
                Save resume link
              </button>
            )}
          </div>
        </>
      ) : (
        <div className="career-actions">
          <button
            onClick={() => {
              setSnapshot(undefined);
              load(setOptions);
            }}
          >
            {linked ? "Change resume" : "Link resume"}
          </button>
          {linked && (
            <>
              <button onClick={() => preview(linked.id, setSnapshot)}>
                Preview linked resume
              </button>
              <button
                onClick={() => {
                  setSnapshot(undefined);
                  setRemoving(true);
                }}
              >
                Unlink resume
              </button>
            </>
          )}
        </div>
      )}
      {snapshot && (
        <section aria-label="Approved resume preview">
          <h4>
            {snapshot.name} · Version {snapshot.number}
          </h4>
          {snapshot.sections.map((s, i) => (
            <div key={i}>
              <strong>{s.heading}</strong>
              <p style={{ whiteSpace: "pre-wrap" }}>{s.text}</p>
            </div>
          ))}
          <button onClick={() => setSnapshot(undefined)}>Close preview</button>
        </section>
      )}
    </section>
  );
}

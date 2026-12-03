import { useState } from "react";
import CompareView from "./components/CompareView";
import Dashboard from "./components/Dashboard";
import EvaluationDetail from "./components/EvaluationDetail";
import SubmitForm from "./components/SubmitForm";
import type { Evaluation } from "./types";
import "./index.css";

type View =
  | { name: "dashboard" }
  | { name: "submit" }
  | { name: "compare" }
  | { name: "evaluation"; id: number };

export default function App() {
  const [view, setView] = useState<View>({ name: "dashboard" });

  return (
    <div className="app">
      <header className="header">
        <h1>AI Code Evaluation Platform</h1>
        <nav>
          <button
            className={view.name === "dashboard" ? "active" : ""}
            onClick={() => setView({ name: "dashboard" })}
          >
            Dashboard
          </button>
          <button
            className={view.name === "submit" ? "active" : ""}
            onClick={() => setView({ name: "submit" })}
          >
            Submit code
          </button>
          <button
            className={view.name === "compare" ? "active" : ""}
            onClick={() => setView({ name: "compare" })}
          >
            Compare models
          </button>
        </nav>
      </header>
      <main>
        {view.name === "dashboard" && (
          <Dashboard
            onSelectEvaluation={(id) => setView({ name: "evaluation", id })}
          />
        )}
        {view.name === "submit" && (
          <SubmitForm
            onEvaluated={(evaluation: Evaluation) =>
              setView({ name: "evaluation", id: evaluation.id })
            }
          />
        )}
        {view.name === "compare" && <CompareView />}
        {view.name === "evaluation" && (
          <EvaluationDetail
            evaluationId={view.id}
            onBack={() => setView({ name: "dashboard" })}
          />
        )}
      </main>
    </div>
  );
}

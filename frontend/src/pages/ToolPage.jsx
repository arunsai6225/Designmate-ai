import { useCallback, useEffect, useState } from "react";
import { Accessibility, AlertCircle, ArrowLeft, FileText, GitBranch, UserRound } from "lucide-react";
import { Link, useSearchParams } from "react-router-dom";
import { api } from "../api/client";
import OutputPanel from "../components/OutputPanel";
import { useToast } from "../components/ToastProvider";
import { Badge, Button, Card, Field } from "../components/ui";

const toolConfig = {
  brief: {
    title: "Product Brief Generator",
    intro: "Turn an idea into a brief that aligns the problem, users, business goals, and scope.",
    outputTitle: "Product brief",
    icon: FileText,
    inputs: [
      { name: "product_idea", label: "Product idea", placeholder: "A college community app for discovering events and student groups…", hint: "Describe the product concept.", required: true },
      { name: "target_audience", label: "Target audience", placeholder: "Undergraduate students, especially first-year and commuter students…", required: true },
      { name: "problem_statement", label: "Problem statement", placeholder: "Students struggle to find relevant campus activities and meet people…", required: true },
      { name: "platform", label: "Platform", placeholder: "Responsive web and iOS app", required: true, singleLine: true },
      { name: "business_goals", label: "Business goals", placeholder: "Increase event discovery and participation; improve student engagement…", required: true },
      { name: "constraints", label: "Constraints", placeholder: "Limited launch timeline, university calendar integration…", required: false },
    ],
  },
  persona: {
    title: "User Persona Generator",
    intro: "Create a synthetic starting persona. It is an AI-generated hypothesis, never validated research.",
    outputTitle: "User persona",
    icon: UserRound,
    inputs: [
      { name: "product_idea", label: "Product idea", placeholder: "A college community app for campus events and student groups…", required: true },
      { name: "target_audience", label: "Target audience", placeholder: "First-year commuter students at a large university…", required: true },
      { name: "research_notes", label: "Research notes", placeholder: "Paste anonymized interview notes or research observations. Leave blank if none.", required: false },
      { name: "user_goals", label: "User goals", placeholder: "Find welcoming events, meet peers, and discover groups that fit…", required: true },
      { name: "known_pain_points", label: "Known pain points", placeholder: "Event details are scattered; joining unfamiliar groups feels intimidating…", required: false },
    ],
  },
  flow: {
    title: "User Flow Generator",
    intro: "Map the steps, decisions, alternate paths, and recovery states for a user goal.",
    outputTitle: "User flow",
    icon: GitBranch,
    inputs: [
      { name: "user_goal", label: "User goal", placeholder: "Find a campus event and reserve a place…", required: true },
      { name: "entry_point", label: "Entry point", placeholder: "Home screen after signing in", required: true },
      { name: "product_context", label: "Product context", placeholder: "CampusConnect lists verified university events with capacity and accessibility details…", required: true },
    ],
  },
  review: {
    title: "Usability & Accessibility Review",
    intro: "Review an interface description with text-based heuristics. This tool does not inspect screenshots.",
    outputTitle: "Usability and accessibility review",
    icon: Accessibility,
    inputs: [
      { name: "feature_description", label: "Feature description", placeholder: "A campus event registration feature…", required: false },
      { name: "design_notes", label: "Design notes", placeholder: "The primary action is Join; event capacity can fill; registration requires a student account…", required: false },
      { name: "interface_description", label: "Interface description", placeholder: "Describe the screen, content, controls, interaction states, or paste interface text…", required: false },
    ],
  },
};

const EMPTY_VALUES = { brief: { product_idea: "", target_audience: "", problem_statement: "", platform: "", business_goals: "", constraints: "" }, persona: { product_idea: "", target_audience: "", research_notes: "", user_goals: "", known_pain_points: "" }, flow: { user_goal: "", entry_point: "", product_context: "" }, review: { feature_description: "", design_notes: "", interface_description: "" } };
const generateMethod = { brief: "generateProductBrief", persona: "generateUserPersona", flow: "generateUserFlow", review: "generateUsabilityReview" };

function validateInput(kind, values) {
  const required = toolConfig[kind].inputs.filter((field) => field.required);
  const missing = required.find((field) => !values[field.name].trim());
  if (missing) return `Complete “${missing.label}” before generating.`;
  if (kind === "review" && !Object.values(values).some((value) => value.trim())) {
    return "Provide a feature description, design notes, or interface description.";
  }
  return "";
}

export default function ToolPage({ kind }) {
  const config = toolConfig[kind];
  const Icon = config.icon;
  const [searchParams] = useSearchParams();
  const [projects, setProjects] = useState([]);
  const [projectId, setProjectId] = useState(searchParams.get("projectId") || "");
  const [values, setValues] = useState(EMPTY_VALUES[kind]);
  const [result, setResult] = useState(null);
  const [error, setError] = useState("");
  const [loading, setLoading] = useState(false);
  const { notify } = useToast();

  useEffect(() => {
    api.getProjects().then(setProjects).catch((requestError) => setError(requestError.message));
  }, []);

  const generate = useCallback(async (event) => {
    event?.preventDefault();
    const validationError = validateInput(kind, values);
    if (validationError) {
      setError(validationError);
      return;
    }
    setLoading(true);
    setError("");
    setResult(null);
    try {
      const response = await api[generateMethod[kind]]({
        ...values,
        project_id: projectId ? Number(projectId) : null,
      });
      setResult(response);
      notify(`${config.outputTitle} generated and saved.`);
    } catch (requestError) {
      setError(requestError.message);
      notify(requestError.message, "error");
    } finally {
      setLoading(false);
    }
  }, [config.outputTitle, kind, notify, projectId, values]);

  function updateField(field, value) {
    setValues((current) => ({ ...current, [field]: value }));
    if (error) setError("");
  }

  return (
    <section className="tool-page">
      <div className="date-line"><span className="date-rule" /> DESIGN TOOL</div>
      <div className="tool-page-heading"><span className="tool-page-icon"><Icon size={19} /></span><div><h1>{config.title}</h1><p className="page-intro">{config.intro}</p></div></div>
      <div className="tool-layout">
        <Card className="tool-form-card">
          <div className="tool-form-top"><span className="section-kicker">YOUR INPUT</span><Badge tone="neutral">Actual AI provider · review the result</Badge></div>
          <form onSubmit={generate} noValidate>
            <div className="form-field"><label htmlFor={`${kind}-project`}>Project <span className="optional-label">Optional</span></label><select id={`${kind}-project`} value={projectId} onChange={(event) => setProjectId(event.target.value)}><option value="">No project selected</option>{projects.map((project) => <option key={project.id} value={project.id}>{project.title}{project.is_sample ? " (sample)" : ""}</option>)}</select><small className="field-hint">Generated output is saved to your library and linked to this project when selected.</small></div>
            {config.inputs.map((field) => <Field key={field.name} id={`${kind}-${field.name}`} label={field.label} as={field.singleLine ? "input" : "textarea"} rows={field.singleLine ? undefined : field.name === "research_notes" || field.name === "interface_description" ? 4 : 3} value={values[field.name]} onChange={(event) => updateField(field.name, event.target.value)} placeholder={field.placeholder} hint={field.hint} maxLength={field.name === "interface_description" ? 4000 : 2500} required={field.required} />)}
            {kind === "persona" && <p className="persona-hypothesis persona-form-note">Personas are synthetic AI-generated hypotheses. Validate them against real user research; do not report them as findings.</p>}
            {kind === "review" && <p className="review-limitation">Text-only review. No screenshot or visual analysis is performed. WCAG references are omitted unless supported by retrieved knowledge.</p>}
            {error && <div className="inline-error" role="alert"><AlertCircle size={16} />{error}</div>}
            <Button type="submit" disabled={loading}>{loading ? <><span className="button-spinner" /> Generating…</> : <><Icon size={15} /> Generate {config.outputTitle.toLowerCase()}</>}</Button>
          </form>
        </Card>
        {result ? <OutputPanel output={result.output} kind={kind} savedOutput={result.saved_output} loading={loading} onRegenerate={generate} /> : <Card className="output-placeholder"><span className="output-placeholder-icon"><Icon size={20} /></span><h2>Your work will appear here</h2><p>Complete the form to get a structured draft. It will be saved automatically to your library and associated with the selected project.</p><div className="placeholder-rule" /><span>YOUR PROCESS, YOUR JUDGMENT</span></Card>}
      </div>
      <Link to={projectId ? `/projects/${projectId}` : "/projects"} className="back-link"><ArrowLeft size={14} />{projectId ? "Back to project" : "Browse projects"}</Link>
    </section>
  );
}

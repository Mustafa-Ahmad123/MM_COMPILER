import { useEffect, useMemo, useRef, useState } from "react";

type IconProps = {
  name:
    | "play"
    | "bolt"
    | "chevron"
    | "terminal"
    | "code"
    | "alert"
    | "check"
    | "filter"
    | "copy"
    | "branch";
  size?: number;
};

function Icon({ name, size = 16 }: IconProps) {
  const paths: Record<IconProps["name"], React.ReactNode> = {
    play: <path d="m9 7 7 5-7 5V7Z" />,
    bolt: <path d="m13 2-8 12h6l-1 8 8-12h-6l1-8Z" />,
    chevron: <path d="m9 18 6-6-6-6" />,
    terminal: (
      <>
        <path d="m4 17 6-5-6-5" />
        <path d="M12 19h8" />
      </>
    ),
    code: (
      <>
        <path d="m8 9-4 3 4 3" />
        <path d="m16 9 4 3-4 3" />
        <path d="m14 5-4 14" />
      </>
    ),
    alert: (
      <>
        <path d="M12 3 2.7 20h18.6L12 3Z" />
        <path d="M12 9v5" />
        <path d="M12 17.5v.1" />
      </>
    ),
    check: <path d="m5 12 4 4L19 6" />,
    filter: <path d="M4 5h16l-6 7v5l-4 2v-7L4 5Z" />,
    copy: (
      <>
        <rect x="8" y="8" width="11" height="11" rx="2" />
        <path d="M16 8V6a2 2 0 0 0-2-2H6a2 2 0 0 0-2 2v8a2 2 0 0 0 2 2h2" />
      </>
    ),
    branch: (
      <>
        <circle cx="6" cy="5" r="2" />
        <circle cx="18" cy="6" r="2" />
        <circle cx="6" cy="19" r="2" />
        <path d="M6 7v10M8 8c2 0 3 2 5 2h3" />
      </>
    ),
  };
  return (
    <svg
      width={size}
      height={size}
      viewBox="0 0 24 24"
      fill="none"
      stroke="currentColor"
      strokeWidth="1.8"
      strokeLinecap="round"
      strokeLinejoin="round"
    >
      {paths[name]}
    </svg>
  );
}

const samples = [
  {
    name: "Full MM Program (IF / WHILE / OUTPUT)",
    code: `INTEGER age = 20;
IF (age >= 18) {
    OUTPUT("Eligible");
} ELSE {
    OUTPUT("Minor");
}
WHILE (age > 18) {
    OUTPUT(age);
    age = age - 1;
}`,
  },
  {
    name: "Optimization & Loop Demo (LICM + Folding)",
    code: `INTEGER a = 2 + 3;
INTEGER b = a;
INTEGER c = (b + 1) + (b + 1);
INTEGER unused = 99 * 0;
INTEGER k = 10;
INTEGER i = 0;
WHILE (i < 3) {
    INTEGER inv = k * 2;
    OUTPUT(inv + i);
    i = i + 1;
}
OUTPUT(c);`,
  },
  {
    name: "Semantic Error Demo (Undeclared / Redeclared / Type Mismatch)",
    code: `INTEGER a = 5;
INTEGER a = 10;
b = 20;
INTEGER c = "hello";
IF (a) {
    OUTPUT(a);
}`,
  },
  {
    name: "Function Overloading & Type Widening",
    code: `INTEGER x = 10;
FLOAT y = x;
STRING msg = "Hi " + "MM";

FUNCTION INTEGER add(INTEGER a, INTEGER b) {
    RETURN a + b;
}

FUNCTION FLOAT add(FLOAT a, FLOAT b) {
    RETURN a + b;
}

INTEGER sum1 = add(2, 3);
FLOAT sum2 = add(2.5, 3.5);
OUTPUT(sum1);`,
  },
];

const phaseMeta = [
  ["01", "Tokens", "tokens.py"],
  ["02", "Lexer", "lexer.py"],
  ["03", "Parser", "parser/"],
  ["04", "Semantic", "semantic/"],
  ["05", "IR Gen", "icg/"],
  ["06", "Optimize", "optimizer/"],
  ["07", "Target", "codegen/"],
];

function Badge({ children, tone = "blue" }: { children: React.ReactNode; tone?: string }) {
  return <span className={`badge badge-${tone}`}>{children}</span>;
}

function Table({
  headers,
  rows,
  compact = false,
}: {
  headers: string[];
  rows: React.ReactNode[][];
  compact?: boolean;
}) {
  return (
    <div className="table-wrap">
      <table className={compact ? "compact" : ""}>
        <thead>
          <tr>
            {headers.map((h) => (
              <th key={h}>{h}</th>
            ))}
          </tr>
        </thead>
        <tbody>
          {rows.map((r, i) => (
            <tr key={i}>
              {r.map((c, j) => (
                <td key={j}>{c}</td>
              ))}
            </tr>
          ))}
        </tbody>
      </table>
    </div>
  );
}

function Panel({
  title,
  eyebrow,
  right,
  children,
  className = "",
}: {
  title: string;
  eyebrow?: string;
  right?: React.ReactNode;
  children: React.ReactNode;
  className?: string;
}) {
  return (
    <section className={`panel ${className}`}>
      <header className="panel-header">
        <div>
          {eyebrow && <span className="eyebrow">{eyebrow}</span>}
          <h3>{title}</h3>
        </div>
        {right}
      </header>
      <div className="panel-body">{children}</div>
    </section>
  );
}

function CodeList({ lines, highlightAdded = false }: { lines: string[]; highlightAdded?: boolean }) {
  return (
    <div className="code-list">
      {lines.map((line, i) => (
        <div className={highlightAdded ? "added" : ""} key={i}>
          <span>{String(i + 1).padStart(2, "0")}</span>
          <code>{line}</code>
        </div>
      ))}
    </div>
  );
}

function ASTBranch({ node }: { node: any }) {
  if (!node) return null;
  if (!node.children || node.children.length === 0) {
    return <div className="tree-leaf">◇ {node.label}</div>;
  }
  return (
    <details open>
      <summary>{node.label}</summary>
      {node.children.map((ch: any, idx: number) => (
        <ASTBranch key={idx} node={ch} />
      ))}
    </details>
  );
}

function LexicalView({ data, scan }: { data: any; scan: boolean }) {
  const [filter, setFilter] = useState("");
  const tokens = data?.tokens || [];
  const visible = tokens.filter(
    (t: any) =>
      !filter ||
      t.type.includes(filter.toUpperCase()) ||
      String(t.value).toLowerCase().includes(filter.toLowerCase()),
  );
  return (
    <div className="content-stack">
      <div className="summary-grid">
        <div className="metric featured">
          <span className="metric-icon">
            <Icon name="code" />
          </span>
          <div>
            <b>{scan ? data?.charCount ?? 0 : tokens.length}</b>
            <small>{scan ? "Source characters" : "Tokens emitted"}</small>
          </div>
        </div>
        <div className="metric">
          <b>{data?.lineCount ?? 0}</b>
          <small>Lines analyzed</small>
        </div>
        <div className="metric">
          <b>{data?.invalidCount ?? 0}</b>
          <small>Invalid lexemes</small>
        </div>
        <div className="metric">
          <b className="good">{data?.timeMs ?? 0} ms</b>
          <small>Analysis time</small>
        </div>
      </div>
      <Panel
        title={scan ? "Token Definitions & Scanner" : "Token Stream"}
        eyebrow={`Phase ${scan ? "01 · compiler/tokens.py" : "02 · compiler/lexer.py"}`}
        right={
          <div className="search">
            <Icon name="filter" size={14} />
            <input
              value={filter}
              onChange={(e) => setFilter(e.target.value)}
              placeholder="Filter tokens…"
            />
          </div>
        }
      >
        {scan && (
          <div className={`notice ${data?.invalidCount ? "warn" : "success"}`}>
            <Icon name={data?.invalidCount ? "alert" : "check"} />
            <div>
              <b>
                {data?.invalidCount
                  ? `${data.invalidCount} invalid lexeme(s) detected`
                  : "Scan completed without lexical errors"}
              </b>
              <span>MM keywords, operators, literals, and comments processed</span>
            </div>
          </div>
        )}
        <Table
          headers={["#", "TOKEN TYPE", "VALUE", "LINE"]}
          rows={visible.map((t: any) => [
            t.index,
            <Badge
              tone={
                t.type === "KEYWORD"
                  ? "purple"
                  : t.type === "IDENTIFIER"
                    ? "blue"
                    : t.type.includes("LITERAL")
                      ? "green"
                      : t.type === "INVALID"
                        ? "red"
                        : "amber"
              }
            >
              {t.type}
            </Badge>,
            <code className="token-value">{t.value}</code>,
            t.line,
          ])}
        />
        <div className="table-footer">
          Showing {visible.length} of {tokens.length} tokens
        </div>
      </Panel>
    </div>
  );
}

function SyntaxView({
  data,
  llLrInput,
  setLlLrInput,
  exprInput,
  setExprInput,
  onRun,
}: {
  data: any;
  llLrInput: string;
  setLlLrInput: (v: string) => void;
  exprInput: string;
  setExprInput: (v: string) => void;
  onRun: () => void;
}) {
  const [tab, setTab] = useState("Recursive Descent");
  const tabs = [
    "Recursive Descent",
    "Grammar Transformations",
    "FIRST / FOLLOW & LL(1)",
    "Operator Precedence",
    "LR Family",
  ];
  const accepted = data?.accepted ?? true;

  return (
    <div className="content-stack">
      <div className="subtabs">
        {tabs.map((t) => (
          <button key={t} onClick={() => setTab(t)} className={tab === t ? "active" : ""}>
            {t}
          </button>
        ))}
      </div>
      {tab === "Recursive Descent" && (
        <>
          <div className={`hero-status ${accepted ? "" : "fail"}`}>
            <div className="status-orb">
              <Icon name={accepted ? "check" : "alert"} size={25} />
            </div>
            <div>
              <span>RECURSIVE DESCENT PARSER</span>
              <h2>{accepted ? "Syntax Analysis Successful" : "Syntax Errors Detected"}</h2>
              <p>
                {accepted
                  ? "All MM productions matched with zero syntax errors."
                  : `${data?.errors?.length ?? 0} syntax error(s) found during parse.`}
              </p>
            </div>
            <Badge tone={accepted ? "green" : "red"}>
              {accepted ? `PASS · ${data?.timeMs ?? 0} MS` : "FAIL"}
            </Badge>
          </div>
          {!accepted && data?.errors?.length > 0 && (
            <Panel title="Syntax Errors" eyebrow="compiler/parser/recursive_descent.py">
              <Table
                headers={["#", "ERROR MESSAGE"]}
                rows={data.errors.map((e: string, i: number) => [i + 1, <code>{e}</code>])}
              />
            </Panel>
          )}
        </>
      )}
      {tab === "Grammar Transformations" && (
        <div className="transforms">
          {(data?.transforms || []).map((x: any) => (
            <Panel
              key={x.title}
              title={x.title}
              right={<Badge tone={x.status === "RESOLVED" ? "blue" : "green"}>{x.status}</Badge>}
            >
              <div className="before-after">
                <div>
                  <small>BEFORE</small>
                  <pre>{x.before}</pre>
                </div>
                <Icon name="chevron" />
                <div>
                  <small>AFTER</small>
                  <pre>{x.after}</pre>
                </div>
              </div>
            </Panel>
          ))}
        </div>
      )}
      {tab === "FIRST / FOLLOW & LL(1)" && (
        <>
          <div className="inline-ctrl">
            <label>LL(1) INPUT STRING</label>
            <input
              value={llLrInput}
              onChange={(e) => setLlLrInput(e.target.value)}
              placeholder="e.g. a b or b a"
            />
            <button className="mini-btn" onClick={onRun}>
              Test LL(1)
            </button>
          </div>
          <div className="two-col">
            <Panel title="FIRST / FOLLOW Sets" eyebrow="S -> A a A b | B b B a">
              <Table
                compact
                headers={["NT", "FIRST", "FOLLOW"]}
                rows={(data?.firstFollow || []).map((r: any) => [
                  <code>{r.nt}</code>,
                  `{ ${r.first} }`,
                  `{ ${r.follow} }`,
                ])}
              />
            </Panel>
            <Panel
              title="LL(1) Parse Trace"
              eyebrow={`Input: ${data?.ll1?.input || "a b"} $`}
              right={
                <Badge tone={data?.ll1?.accepted ? "green" : "red"}>
                  {data?.ll1?.accepted ? "ACCEPTED" : "REJECTED"}
                </Badge>
              }
            >
              <Table
                compact
                headers={["STACK", "INPUT", "ACTION"]}
                rows={(data?.ll1?.steps || []).map((st: any) => [
                  <code>{st[0]}</code>,
                  <code>{st[1]}</code>,
                  st[2],
                ])}
              />
            </Panel>
          </div>
        </>
      )}
      {tab === "Operator Precedence" && (
        <>
          <div className="inline-ctrl">
            <label>EXPRESSION INPUT</label>
            <input
              value={exprInput}
              onChange={(e) => setExprInput(e.target.value)}
              placeholder="e.g. a + b * (c - 2)"
            />
            <button className="mini-btn" onClick={onRun}>
              Test Expression
            </button>
          </div>
          <div className="two-col">
            <Panel title="Precedence Relation Matrix" eyebrow="Real relations from operator_precedence.py">
              <Table
                compact
                headers={["", ...(data?.opPrec?.ops || [])]}
                rows={(data?.opPrec?.ops || []).map((op: string, i: number) => [
                  <code>{op}</code>,
                  ...(data?.opPrec?.matrix?.[i] || []).map((rel: string) => (
                    <b className={`relation ${rel === "<" ? "r0" : rel === ">" ? "r1" : "r2"}`}>
                      {rel}
                    </b>
                  )),
                ])}
              />
            </Panel>
            <Panel
              title="Shift-Reduce Trace"
              eyebrow={`Expression: ${data?.shiftReduce?.input || "a + b * c"}`}
              right={
                <Badge tone={data?.shiftReduce?.accepted ? "green" : "red"}>
                  {data?.shiftReduce?.accepted ? "ACCEPTED" : "ERROR"}
                </Badge>
              }
            >
              <Table
                compact
                headers={["STACK", "INPUT", "ACTION"]}
                rows={(data?.shiftReduce?.steps || []).map((st: any) => [
                  <code>{st[0]}</code>,
                  <code>{st[1]}</code>,
                  st[2],
                ])}
              />
            </Panel>
          </div>
        </>
      )}
      {tab === "LR Family" && (
        <>
          <div className="inline-ctrl">
            <label>LR INPUT STRING</label>
            <input
              value={llLrInput}
              onChange={(e) => setLlLrInput(e.target.value)}
              placeholder="e.g. a b or b a"
            />
            <button className="mini-btn" onClick={onRun}>
              Test LR Family
            </button>
          </div>
          <div className="lr-cards">
            {(data?.lrFamily || []).map((x: any) => (
              <div className={`lr-card ${x.accepted ? "selected" : ""}`} key={x.name}>
                <span>{x.name}</span>
                <b>{x.states}</b>
                <small>STATES</small>
                <p>{x.conflicts} conflicts</p>
                <Badge tone={x.accepted ? "green" : "amber"}>
                  {x.accepted ? "ACCEPT" : "CONFLICT"}
                </Badge>
              </div>
            ))}
          </div>
        </>
      )}
    </div>
  );
}

function SemanticView({
  data,
  sddExpr,
  setSddExpr,
  sddDecl,
  setSddDecl,
  onRun,
}: {
  data: any;
  sddExpr: string;
  setSddExpr: (v: string) => void;
  sddDecl: string;
  setSddDecl: (v: string) => void;
  onRun: () => void;
}) {
  const [tab, setTab] = useState("AST & DAG");
  const tabs = ["AST & DAG", "SDD / SDT", "Symbol Table & Types"];

  return (
    <div className="content-stack">
      <div className="subtabs">
        {tabs.map((t) => (
          <button key={t} onClick={() => setTab(t)} className={tab === t ? "active" : ""}>
            {t}
          </button>
        ))}
      </div>
      {tab === "AST & DAG" && (
        <div className="two-col semantic-grid">
          <Panel title="Abstract Syntax Tree" eyebrow="compiler/semantic/ast_builder.py">
            <div className="ast">
              {data?.ast ? <ASTBranch node={data.ast} /> : <span>Fix syntax errors to view AST.</span>}
            </div>
          </Panel>
          <Panel title="DAG Nodes" eyebrow="Common subexpression elimination">
            <Table
              compact
              headers={["ID", "OP / LEAF", "LEFT", "RIGHT"]}
              rows={(data?.dag || []).map((n: any) => [
                <Badge tone="blue">{n.id}</Badge>,
                n.op,
                n.left,
                n.right,
              ])}
            />
            <div className="notice info" style={{ marginTop: 10 }}>
              <Icon name="branch" />
              <div>
                <b>{data?.dagReused ?? 0} shared node(s) reused</b>
                <span>Identical subexpressions point to the same DAG node</span>
              </div>
            </div>
          </Panel>
        </div>
      )}
      {tab === "SDD / SDT" && (
        <>
          <div className="inline-ctrl">
            <label>S-ATTR EXPR</label>
            <input value={sddExpr} onChange={(e) => setSddExpr(e.target.value)} />
            <label>L-ATTR DECL</label>
            <input value={sddDecl} onChange={(e) => setSddDecl(e.target.value)} />
            <button className="mini-btn" onClick={onRun}>
              Evaluate SDD
            </button>
          </div>
          <div className="two-col">
            <Panel title="S-Attributed Evaluation" eyebrow={`Bottom-up · ${sddExpr}`}>
              <Table
                compact
                headers={["#", "STEP"]}
                rows={(data?.sddS || []).map((s: string, i: number) => [i + 1, <code>{s}</code>])}
              />
              <div className="output-strip">
                <span>POSTFIX SDT (VAL = {data?.sddVal})</span>
                <code>{data?.sddPostfix || ""}</code>
              </div>
            </Panel>
            <Panel title="L-Attributed Propagation" eyebrow={`Top-down · ${sddDecl}`}>
              <Table
                compact
                headers={["#", "STEP"]}
                rows={(data?.sddL || []).map((s: string, i: number) => [i + 1, <code>{s}</code>])}
              />
            </Panel>
          </div>
        </>
      )}
      {tab === "Symbol Table & Types" && (
        <>
          <Panel title="Scoped Symbol Table" eyebrow={`${(data?.symbols || []).length} declarations`}>
            <Table
              headers={["NAME", "KIND", "TYPE", "SCOPE", "LINE"]}
              rows={(data?.symbols || []).map((s: any) => [
                s.name,
                <Badge tone={s.kind === "FUNCTION" ? "purple" : "blue"}>{s.kind}</Badge>,
                <code>{s.type}</code>,
                s.scope,
                s.line,
              ])}
            />
          </Panel>
          {(data?.notes || []).map((n: string, i: number) => (
            <div className="notice info" key={i}>
              <Icon name="check" />
              <div>
                <b>Type / Overload Resolution</b>
                <span>{n}</span>
              </div>
            </div>
          ))}
          {(data?.errors || []).map((e: string, i: number) => (
            <div className="notice warn" key={i}>
              <Icon name="alert" />
              <div>
                <b>Semantic Error</b>
                <span>{e}</span>
              </div>
            </div>
          ))}
        </>
      )}
    </div>
  );
}

function IRView({ data, onCopy }: { data: any; onCopy: (text: string) => void }) {
  const [view, setView] = useState("split");
  const tac = data?.tac || [];
  const quads = data?.quadruples || [];

  return (
    <div className="content-stack">
      <div className="viewbar">
        <div>
          <b>Intermediate Representation</b>
          <span>{tac.length} TAC instructions</span>
        </div>
        <div className="segmented">
          {["tac", "split", "quad"].map((x) => (
            <button className={view === x ? "active" : ""} onClick={() => setView(x)} key={x}>
              {x === "tac" ? "TAC" : x === "quad" ? "Quadruples" : "Split view"}
            </button>
          ))}
        </div>
      </div>
      <div className={`ir-grid ${view}`}>
        {view !== "quad" && (
          <Panel
            title="Three-Address Code"
            eyebrow="compiler/icg/"
            right={
              <button className="icon-btn" onClick={() => onCopy(tac.join("\n"))} title="Copy TAC">
                <Icon name="copy" />
              </button>
            }
          >
            <CodeList lines={tac} />
          </Panel>
        )}
        {view !== "tac" && (
          <Panel title="Quadruples" eyebrow="OP · ARG1 · ARG2 · RESULT">
            <Table
              compact
              headers={["#", "OP", "ARG1", "ARG2", "RESULT"]}
              rows={quads.map((q: any) => [q.index, q.op, q.arg1, q.arg2, q.result])}
            />
          </Panel>
        )}
      </div>
    </div>
  );
}

function OptimizeView({ data }: { data: any }) {
  const orig = data?.originalTac || [];
  const opt = data?.optimizedTac || [];
  const pct = data?.reductionPct ?? 0;

  return (
    <div className="content-stack">
      <div className="optimization-head">
        <div>
          <span>OPTIMIZATION PIPELINE COMPLETE</span>
          <h2>{pct}% fewer instructions</h2>
          <p>
            {orig.length} original → {opt.length} optimized instructions
          </p>
        </div>
        <div className="score-ring">
          {pct}
          <small>%</small>
        </div>
      </div>
      <Panel title="Control-Flow Graph" eyebrow={`${(data?.blocks || []).length} basic blocks`}>
        <div className="cfg-flow">
          {(data?.blocks || []).map((b: any) => (
            <div className="block-card" key={b.name}>
              <b>
                {b.name} → [{b.succs.length ? b.succs.join(", ") : "EXIT"}]
              </b>
              <pre>{b.lines.join("\n")}</pre>
            </div>
          ))}
        </div>
      </Panel>
      <Panel title="Optimization Pass Summary" eyebrow="8 optimization passes">
        <div className="pass-grid">
          {(data?.passes || []).map((p: any) => (
            <div className="pass" key={p.name}>
              <span className={p.count > 0 ? "green-dot" : "amber-dot"}></span>
              <div>
                <b>{p.name}</b>
                <small>{p.count} improvement(s)</small>
              </div>
              <Icon name="check" size={14} />
            </div>
          ))}
        </div>
      </Panel>
      <div className="diff-grid">
        <Panel title="Original TAC" eyebrow={`${orig.length} instructions`}>
          <CodeList lines={orig} />
        </Panel>
        <Panel title="Optimized TAC" eyebrow={`${opt.length} instructions`}>
          <CodeList lines={opt} highlightAdded />
        </Panel>
      </div>
    </div>
  );
}

function TargetView({
  data,
  running,
  onCopy,
}: {
  data: any;
  running: boolean;
  onCopy: (text: string) => void;
}) {
  const [cleared, setCleared] = useState(false);
  const asm = data?.asm || [];
  const outputs = cleared ? [] : data?.outputs || [];
  const regs = data?.regs || { R0: 0, R1: 0, R2: 0, R3: 0 };

  return (
    <div className="content-stack">
      <div className="target-summary">
        <div>
          <span>TARGET</span>
          <b>MM-VM / 32-bit</b>
        </div>
        <div>
          <span>INSTRUCTIONS</span>
          <b>{asm.length}</b>
        </div>
        <div>
          <span>REGISTERS</span>
          <b>4 / 4</b>
        </div>
        <div className="cost">
          <span>TOTAL EST. COST</span>
          <b>
            {data?.totalCost ?? 0} <small>units</small>
          </b>
        </div>
      </div>
      <div className="target-grid">
        <Panel
          title="Target Assembly"
          eyebrow="compiler/codegen/"
          right={
            <button className="icon-btn" onClick={() => onCopy(asm.join("\n"))} title="Copy Assembly">
              <Icon name="copy" />
            </button>
          }
        >
          <CodeList lines={asm} />
        </Panel>
        <div className="content-stack">
          <Panel title="Register Allocation" eyebrow="R0–R3">
            <Table
              compact
              headers={["TEMP / VAR", "REGISTER"]}
              rows={(data?.allocations || []).map((a: any) => [
                <code>{a.var}</code>,
                <Badge tone="blue">{a.reg}</Badge>,
              ])}
            />
          </Panel>
          <Panel
            title="MM Virtual Machine"
            eyebrow={running ? "Execution complete" : "Ready"}
            right={
              <span className={`live ${running ? "on" : ""}`}>
                <i></i>
                {running ? "HALTED" : "IDLE"}
              </span>
            }
          >
            <div className="console">
              <div>
                <span>MM-VM Simulator</span>
                <button className="clear-btn" onClick={() => setCleared(true)}>
                  clear
                </button>
              </div>
              <pre>
                <em>$ run main.mm</em>
                {"\n"}
                {outputs.length > 0 ? outputs.join("\n") + "\n" : "(no output)\n"}
                <b>Process exited with code 0</b>
              </pre>
            </div>
            <div className="registers">
              {Object.entries(regs).map(([r, v]) => (
                <code key={r}>
                  {r}: {String(v)}
                </code>
              ))}
            </div>
          </Panel>
        </div>
      </div>
    </div>
  );
}

function highlightCode(code: string) {
  const escaped = code.replace(/&/g, "&amp;").replace(/</g, "&lt;").replace(/>/g, "&gt;");
  return escaped
    .replace(/(&quot;.*?&quot;|".*?")/g, '<span class="str">$1</span>')
    .replace(
      /\b(FUNCTION|INTEGER|FLOAT|CHARACTER|STRING|BOOL|VOID|RETURN|IF|ELSE|SWITCH|CASE|DEFAULT|FOR|WHILE|DO|INPUT|OUTPUT|AND|OR|NOT|TRUE|FALSE)\b/g,
      '<span class="kw">$1</span>',
    )
    .replace(/\b(\d+(?:\.\d+)?)\b/g, '<span class="num">$1</span>')
    .replace(/(\/\/.*)$/gm, '<span class="comment">$1</span>');
}

export default function App() {
  const [sampleIndex, setSampleIndex] = useState(0);
  const [code, setCode] = useState(samples[0].code);
  const [phase, setPhase] = useState(0);
  const [compiledData, setCompiledData] = useState<any>(null);
  const [loading, setLoading] = useState(false);
  const [apiError, setApiError] = useState<string | null>(null);
  const [diagOpen, setDiagOpen] = useState(true);
  const [cursor, setCursor] = useState({ ln: 1, col: 1 });
  const [copiedToast, setCopiedToast] = useState(false);
  const [llLrInput, setLlLrInput] = useState("a b");
  const [exprInput, setExprInput] = useState("a + b * c");
  const [sddExpr, setSddExpr] = useState("2 + 3 * 4");
  const [sddDecl, setSddDecl] = useState("INTEGER x, y, z");
  const textareaRef = useRef<HTMLTextAreaElement | null>(null);
  const fileInputRef = useRef<HTMLInputElement | null>(null);

  const lines = code.split("\n");
  const highlighted = useMemo(() => highlightCode(code), [code]);
  const diagnostics = compiledData?.diagnostics || [];
  const hasErrors = diagnostics.length > 0;

  async function runCompile(sourceText = code, targetPhase?: number) {
    setLoading(true);
    setApiError(null);
    try {
      const resp = await fetch("/api/compile", {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({
          code: sourceText,
          llLrInput,
          exprInput,
          sddExpr,
          sddDecl,
        }),
      });
      if (!resp.ok) {
        throw new Error(`HTTP ${resp.status}`);
      }
      const data = await resp.json();
      setCompiledData(data);
      if (targetPhase !== undefined) {
        setPhase(targetPhase);
      } else if (data.diagnostics?.length) {
        setDiagOpen(true);
      }
    } catch {
      setApiError("Backend API offline — start it with: python api.py");
    } finally {
      setLoading(false);
    }
  }

  useEffect(() => {
    runCompile(samples[0].code);
  }, []);

  function chooseSample(i: number) {
    setSampleIndex(i);
    setCode(samples[i].code);
    runCompile(samples[i].code, 0);
  }

  function handleCopy(text: string) {
    navigator.clipboard?.writeText(text);
    setCopiedToast(true);
    setTimeout(() => setCopiedToast(false), 1200);
  }

  function jumpToLine(lineNumber: number) {
    const el = textareaRef.current;
    if (!el) return;
    const allLines = code.split("\n");
    let offset = 0;
    for (let i = 0; i < Math.min(lineNumber - 1, allLines.length); i++) {
      offset += allLines[i].length + 1;
    }
    el.focus();
    el.setSelectionRange(offset, offset + (allLines[lineNumber - 1]?.length || 0));
    setCursor({ ln: lineNumber, col: 1 });
  }

  function updateCursor() {
    const el = textareaRef.current;
    if (!el) return;
    const before = el.value.slice(0, el.selectionStart).split("\n");
    setCursor({ ln: before.length, col: before[before.length - 1].length + 1 });
  }

  function handleUpload(e: React.ChangeEvent<HTMLInputElement>) {
    const file = e.target.files?.[0];
    if (!file) return;
    const reader = new FileReader();
    reader.onload = () => {
      const txt = String(reader.result || "");
      setCode(txt);
      runCompile(txt);
    };
    reader.readAsText(file);
  }

  function handleDownload() {
    const blob = new Blob([code], { type: "text/plain;charset=utf-8" });
    const url = URL.createObjectURL(blob);
    const a = document.createElement("a");
    a.href = url;
    a.download = "input.mm";
    a.click();
    URL.revokeObjectURL(url);
  }

  function renderPhase() {
    if (!compiledData) {
      return <div className="no-errors">Compiling…</div>;
    }
    if (phase < 2) return <LexicalView data={compiledData.lexer} scan={phase === 0} />;
    if (phase === 2) {
      return (
        <SyntaxView
          data={compiledData.syntax}
          llLrInput={llLrInput}
          setLlLrInput={setLlLrInput}
          exprInput={exprInput}
          setExprInput={setExprInput}
          onRun={() => runCompile(code)}
        />
      );
    }
    if (phase === 3) {
      return (
        <SemanticView
          data={compiledData.semantic}
          sddExpr={sddExpr}
          setSddExpr={setSddExpr}
          sddDecl={sddDecl}
          setSddDecl={setSddDecl}
          onRun={() => runCompile(code)}
        />
      );
    }
    if (phase === 4) return <IRView data={compiledData.icg} onCopy={handleCopy} />;
    if (phase === 5) return <OptimizeView data={compiledData.optimizer} />;
    return (
      <TargetView
        data={compiledData.codegen}
        running={Boolean(compiledData.ok)}
        onCopy={handleCopy}
      />
    );
  }

  const phaseTimes = [
    compiledData?.lexer?.timeMs ?? 0,
    compiledData?.lexer?.timeMs ?? 0,
    compiledData?.syntax?.timeMs ?? 0,
    compiledData?.semantic?.timeMs ?? 0,
    compiledData?.icg?.timeMs ?? 0,
    compiledData?.optimizer?.timeMs ?? 0,
    compiledData?.codegen?.timeMs ?? 0,
  ];

  return (
    <div className="app-shell">
      <header className="topbar">
        <div className="brand">
          <div className="logo">
            <span>MM</span>
          </div>
          <div>
            <h1>
              MM Compiler <span>Studio</span>
            </h1>
            <p>Python compiler toolchain</p>
          </div>
        </div>
        <div className="header-center">
          <label>EXAMPLE PROGRAM</label>
          <div className="select-wrap">
            <select value={sampleIndex} onChange={(e) => chooseSample(+e.target.value)}>
              {samples.map((s, i) => (
                <option key={s.name} value={i}>
                  {s.name}
                </option>
              ))}
            </select>
            <Icon name="chevron" size={14} />
          </div>
        </div>
        <div className="header-actions">
          <div className={`status-pill ${hasErrors || apiError ? "error" : ""}`}>
            <i></i>
            <span>
              {apiError
                ? "API Offline"
                : hasErrors
                  ? `${diagnostics.length} Error(s)`
                  : "All 7 Phases Ready"}
            </span>
          </div>
          <button
            className="btn secondary"
            disabled={loading}
            onClick={() => runCompile(code, Math.min(6, phase + 1))}
          >
            <Icon name="play" />
            Next Phase
          </button>
          <button
            className="btn primary"
            disabled={loading}
            onClick={() => runCompile(code, hasErrors ? 3 : 6)}
          >
            <Icon name="bolt" />
            {loading ? "Compiling…" : "Compile & Run All Phases"}
          </button>
        </div>
      </header>

      <main className="workspace">
        <section className="editor-pane">
          <div className="pane-title">
            <div>
              <Icon name="code" />
              <span>MM SOURCE</span>
            </div>
            <div className="file-tab">
              <i></i>input.mm
            </div>
            <input
              ref={fileInputRef}
              type="file"
              accept=".mm,.txt"
              style={{ display: "none" }}
              onChange={handleUpload}
            />
            <button className="icon-btn" onClick={() => fileInputRef.current?.click()}>
              Upload
            </button>
            <button className="icon-btn" style={{ marginLeft: 0 }} onClick={handleDownload}>
              Download
            </button>
            <button className="icon-btn" style={{ marginLeft: 0 }} onClick={() => setCode("")}>
              Clear
            </button>
            <button className="icon-btn" style={{ marginLeft: 0 }} onClick={() => handleCopy(code)}>
              <Icon name="copy" />
              {copiedToast && <span>Copied</span>}
            </button>
          </div>
          <div className="editor-wrap">
            <div className="gutter">
              {lines.map((_, i) => (
                <span
                  key={i}
                  className={diagnostics.some((d: any) => d.line === i + 1) ? "error-line" : ""}
                >
                  {i + 1}
                </span>
              ))}
            </div>
            <pre
              className="highlight"
              aria-hidden
              dangerouslySetInnerHTML={{ __html: highlighted + "\n" }}
            />
            <textarea
              ref={textareaRef}
              value={code}
              onChange={(e) => setCode(e.target.value)}
              onClick={updateCursor}
              onKeyUp={updateCursor}
              onKeyDown={(e) => {
                if ((e.ctrlKey || e.metaKey) && e.key === "Enter") {
                  e.preventDefault();
                  runCompile(code);
                }
              }}
              spellCheck={false}
              aria-label="MM source code editor"
            />
          </div>
          <div className={`diagnostics ${diagOpen ? "open" : ""}`}>
            <button className="diag-head" onClick={() => setDiagOpen(!diagOpen)}>
              <div>
                <Icon name={hasErrors || apiError ? "alert" : "check"} />
                <b>DIAGNOSTICS</b>
                <Badge tone={hasErrors || apiError ? "red" : "green"}>{diagnostics.length}</Badge>
              </div>
              <div>
                <span>
                  LEX{" "}
                  <b>{diagnostics.filter((d: any) => d.phase === "LEX").length}</b>
                </span>
                <span>
                  SYN{" "}
                  <b>{diagnostics.filter((d: any) => d.phase === "SYN").length}</b>
                </span>
                <span>
                  SEM{" "}
                  <b className={hasErrors ? "bad" : ""}>
                    {diagnostics.filter((d: any) => d.phase === "SEM").length}
                  </b>
                </span>
                <span className="collapse">{diagOpen ? "⌄" : "⌃"}</span>
              </div>
            </button>
            {diagOpen && (
              <div className="diag-body">
                {apiError ? (
                  <div className="no-errors">{apiError}</div>
                ) : hasErrors ? (
                  diagnostics.map((d: any, i: number) => (
                    <button key={i} onClick={() => jumpToLine(d.line)}>
                      <Badge tone="red">{d.phase}</Badge>
                      <code>Ln {d.line}</code>
                      <span>{d.message}</span>
                    </button>
                  ))
                ) : (
                  <div className="no-errors">
                    <Icon name="check" />
                    <span>No problems detected. Source compiled cleanly.</span>
                  </div>
                )}
              </div>
            )}
          </div>
          <footer className="editor-status">
            <span>
              <Icon name="branch" size={13} /> mashaf
            </span>
            <span>
              Ln {cursor.ln}, Col {cursor.col}
            </span>
            <span>UTF-8</span>
            <Badge tone="blue">MM</Badge>
          </footer>
        </section>

        <section className="inspector">
          <div className="phase-rail">
            {phaseMeta.map((p, i) => (
              <button
                key={p[0]}
                onClick={() => setPhase(i)}
                className={`${phase === i ? "active" : ""} ${compiledData?.ok ? "complete" : ""}`}
              >
                <span>{compiledData?.ok ? <Icon name="check" size={14} /> : p[0]}</span>
                <div>
                  <b>{p[1]}</b>
                  <small>{p[2]}</small>
                </div>
                {i < 6 && <i />}
              </button>
            ))}
          </div>
          <div className="inspector-title">
            <div>
              <span>PHASE {phase + 1} OF 7</span>
              <h2>
                {
                  [
                    "Token Definitions & Scanning",
                    "Lexical Analysis",
                    "Syntax Analysis",
                    "SDT & Semantic Analysis",
                    "Intermediate Code Generation",
                    "Code Optimization",
                    "Target Code & Simulator",
                  ][phase]
                }
              </h2>
            </div>
            <div className="phase-time">
              <span>{compiledData ? "COMPLETED" : "READY"}</span>
              <b>{phaseTimes[phase]} ms</b>
            </div>
          </div>
          <div className="inspector-scroll">{renderPhase()}</div>
        </section>
      </main>
    </div>
  );
}

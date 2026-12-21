/** Shared provider-independent protocol; no network or model invocation. */
export type JSONValue = null | boolean | number | string | JSONValue[] | { [key: string]: JSONValue };
export interface JudgmentRequest {
  format: 1;
  checkpoint: string;
  binding: { package_sha256: string; input_sha256: string };
  prior_results_sha256: string;
  instructions: string;
  context: Record<string, JSONValue>;
  response_schema: Record<string, JSONValue>;
  request_sha256: string;
  human_approval: null;
}
export interface JudgmentDecision {
  request_sha256: string;
  response: JSONValue;
  author: { kind: 'model' | 'human' | 'synthetic-test'; name: string };
}
export type DecisionMap = Record<string, JudgmentDecision>;
export type WorkflowStatus = 'COMPLETE' | 'WAITING_FOR_JUDGMENT' | 'ERROR';

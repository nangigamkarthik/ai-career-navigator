import { proxy } from "../../session-proxy";
async function handle(
  request: Request,
  context: { params: Promise<{ parts?: string[] }> },
) {
  const { parts = [] } = await context.params;
  return proxy(request, "resume-exports", parts.join("/"));
}
export { handle as GET };

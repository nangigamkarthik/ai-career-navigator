import { proxy } from "../../session-proxy";
export async function GET(
  request: Request,
  context: { params: Promise<{ id: string }> },
) {
  return proxy(request, "background-jobs", (await context.params).id);
}

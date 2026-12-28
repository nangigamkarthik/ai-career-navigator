import { proxy } from "../../session-proxy";
type Context = { params: Promise<{ operation: string }> };

export async function POST(request: Request, context: Context) {
  const { operation } = await context.params;
  if (
    operation !== "login" &&
    operation !== "refresh" &&
    operation !== "logout"
  )
    return new Response(null, { status: 404 });
  return proxy(request, operation);
}

export async function GET(request: Request, context: Context) {
  if ((await context.params).operation !== "csrf")
    return new Response(null, { status: 404 });
  return proxy(request, "csrf");
}

import { proxy } from "../../session-proxy";
export async function POST(request: Request) {
  return proxy(request, "export");
}

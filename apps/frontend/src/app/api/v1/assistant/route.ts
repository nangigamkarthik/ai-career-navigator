import { proxy } from "../session-proxy";
export function POST(request: Request) {
  return proxy(request, "assistant");
}

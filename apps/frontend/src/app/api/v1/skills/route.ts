import { proxy } from "../session-proxy";
export function GET(request: Request) {
  return proxy(request, "skills");
}

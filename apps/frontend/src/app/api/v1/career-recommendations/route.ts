import { proxy } from "../session-proxy";
function handle(request: Request) {
  return proxy(request, "career-recommendations");
}
export { handle as GET, handle as POST };

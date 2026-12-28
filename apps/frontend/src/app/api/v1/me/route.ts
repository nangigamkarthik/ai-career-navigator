import { proxy } from "../session-proxy";

export async function GET(request: Request) {
  return proxy(request, "me");
}

export async function PATCH(request: Request) {
  return proxy(request, "me");
}

export async function DELETE(request: Request) {
  return proxy(request, "me");
}

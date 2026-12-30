import type { System } from "./release";

export function visitorSystem(userAgent: string): System | "other" {
  if (userAgent.includes("Windows")) {
    return "windows";
  }

  if (userAgent.includes("Linux") && !userAgent.includes("Android")) {
    return "linux";
  }

  return "other";
}

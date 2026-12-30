import { z } from "astro/zod";

export const REPOSITORY =
  "k0pernikus/save-game-editor-for-marvel-midnight-suns";

const Release = z.object({
  tag_name: z.string(),
  html_url: z.url(),
  published_at: z.iso.datetime(),
  assets: z.array(
    z.object({
      name: z.string(),
      size: z.number(),
      browser_download_url: z.url(),
    }),
  ),
});

export type System = "windows" | "linux";

export interface Download {
  system: System;
  label: string;
  url: string;
  size: string;
}

export interface LatestRelease {
  version: string;
  url: string;
  published: Date;
  editors: Download[];
  commands: Download[];
}

const megabytes = new Intl.NumberFormat("en", {
  style: "unit",
  unit: "megabyte",
  maximumFractionDigits: 0,
});

export async function latestRelease(): Promise<LatestRelease> {
  const { GITHUB_TOKEN: token } = process.env;
  const response = await fetch(
    `https://api.github.com/repos/${REPOSITORY}/releases/latest`,
    { headers: token ? { authorization: `Bearer ${token}` } : {} },
  );
  if (!response.ok) {
    throw new Error(`GitHub answered ${response.status} for the release`);
  }

  const release = Release.parse(await response.json());

  function download(system: System, label: string, ending: string): Download {
    const asset = release.assets.find((one) => one.name.endsWith(ending));
    if (!asset) {
      throw new Error(`${release.tag_name} has no file ending in ${ending}`);
    }

    return {
      system,
      label,
      url: asset.browser_download_url,
      size: megabytes.format(asset.size / 2 ** 20),
    };
  }

  return {
    version: release.tag_name,
    url: release.html_url,
    published: new Date(release.published_at),
    editors: [
      download("windows", "Windows", "gui-windows.zip"),
      download("linux", "Linux", "gui-linux.tar.xz"),
    ],
    commands: [
      download("windows", "Windows", "cli-windows.zip"),
      download("linux", "Linux", "cli-linux.tar.xz"),
    ],
  };
}

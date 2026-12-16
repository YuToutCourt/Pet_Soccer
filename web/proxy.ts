// Langue dans l'adresse : /fr, /en, /pl. Une adresse sans langue (anciens liens, « / ») est redirigée vers la
// dernière langue choisie (cookie), sinon celle du navigateur (Accept-Language), sinon le français.
// La page d'un joueur, d'un match... qui n'existe pas répond 404 (lib/exists.ts).
import { NextResponse, type NextRequest } from "next/server";
import { pageExists } from "@/lib/exists";
import { DEFAULT_LANG, isLang, LANG_COOKIE, type Lang } from "@/lib/i18n";

function fromHeader(header: string | null): Lang | null {
  if (!header) return null;
  const prefs = header
    .split(",")
    .map((part) => {
      const [tag, ...params] = part.trim().split(";");
      const q = params.map((p) => p.trim()).find((p) => p.startsWith("q="));
      return { lang: tag.toLowerCase().split("-")[0], q: q ? Number(q.slice(2)) || 0 : 1 };
    })
    .filter((p) => p.q > 0)
    .sort((a, b) => b.q - a.q);
  const hit = prefs.find((p) => isLang(p.lang));
  return hit ? (hit.lang as Lang) : null;
}

/** La page demandée par un navigateur ou un robot (pas les données d'une navigation dans le site ni un préchargement :
 * ceux-là affichent déjà la page « introuvable », et ne coûtent ainsi aucune requête de plus à la base). */
function wantsHtml(request: NextRequest): boolean {
  return request.method === "GET" && (request.headers.get("accept") ?? "").includes("text/html");
}

async function missing(segments: string[]): Promise<boolean> {
  try {
    return !(await pageExists(segments));
  } catch {
    return false; // base injoignable : la page décide, comme avant
  }
}

export async function proxy(request: NextRequest) {
  const { pathname } = request.nextUrl;
  const segments = pathname.split("/").filter(Boolean);
  const first = segments[0];

  if (isLang(first)) {
    let res: NextResponse;
    if (wantsHtml(request) && (await missing(segments.slice(1)))) {
      // une adresse sans page : Next affiche not-found.tsx avec le statut 404, l'adresse reste celle demandée
      const url = request.nextUrl.clone();
      url.pathname = `/${first}/introuvable`;
      res = NextResponse.rewrite(url);
    } else {
      res = NextResponse.next();
    }
    // retient la langue de la page vue, pour les prochains liens sans langue
    if (request.cookies.get(LANG_COOKIE)?.value !== first) {
      res.cookies.set(LANG_COOKIE, first, { path: "/", maxAge: 60 * 60 * 24 * 365, sameSite: "lax" });
    }
    return res;
  }

  const cookie = request.cookies.get(LANG_COOKIE)?.value;
  const lang = isLang(cookie) ? cookie : fromHeader(request.headers.get("accept-language")) ?? DEFAULT_LANG;
  const url = request.nextUrl.clone();
  url.pathname = `/${lang}${pathname === "/" ? "" : pathname}`;
  return NextResponse.redirect(url);
}

export const config = {
  // pas les fichiers (img/, video/, icon.png…), ni l'API, ni les fichiers internes de Next
  matcher: ["/((?!api|_next|.*\\..*).*)"],
};

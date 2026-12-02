// Langue dans l'adresse : /fr, /en, /pl. Une adresse sans langue (anciens liens, « / ») est redirigée vers la
// dernière langue choisie (cookie), sinon celle du navigateur (Accept-Language), sinon le français.
import { NextResponse, type NextRequest } from "next/server";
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

export function proxy(request: NextRequest) {
  const { pathname } = request.nextUrl;
  const first = pathname.split("/")[1];

  if (isLang(first)) {
    // retient la langue de la page vue, pour les prochains liens sans langue
    const res = NextResponse.next();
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

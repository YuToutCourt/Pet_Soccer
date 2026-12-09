// [mod] winfix : fenetre moderne pour Pet Soccer.
//
// Compile en dinput.dll, pose a cote de PetSoccer.bum. ChromeEngine.dll importe DINPUT.dll : Windows charge ce fichier
// avant celui du systeme, qui est ensuite charge par ce DLL. Rien n'est modifie dans les fichiers du jeu.
//
// - Fenetre classique (reduire, agrandir, fermer, redimensionnable) ou plein ecran sans bord (F11 ou Alt+Entree),
//   sans jamais changer la resolution de l'ecran (ChangeDisplaySettingsA neutralise).
// - Le moteur dessine dans un framebuffer hors ecran a sa resolution (640x480 a 1024x768) ; a chaque image, il est
//   agrandi dans la fenetre en gardant le 4:3 (bandes noires).
// - La souris n'est plus capturee (DirectInput non exclusif) ; le curseur du jeu suit le curseur Windows.
// - Placement et mode retenus dans winfix.ini. Journal dans winfix.log.
//
// Voir notes/window.md.
#define DIRECTINPUT_VERSION 0x0700
#include <windows.h>
#include <dinput.h>
#include <GL/gl.h>
#include <stdio.h>
#include <math.h>

// ---------------------------------------------------------------------------------------------------------------
// Journal et reglages

static FILE *g_log;
static char g_ini[MAX_PATH];

static void L(const char *fmt, ...) {
    if (!g_log) return;
    SYSTEMTIME t; GetLocalTime(&t);
    fprintf(g_log, "%02d:%02d:%02d.%03d ", t.wHour, t.wMinute, t.wSecond, t.wMilliseconds);
    va_list a; va_start(a, fmt); vfprintf(g_log, fmt, a); va_end(a);
    fputc('\n', g_log); fflush(g_log);
}

static int ini_get(const char *key, int def) { return GetPrivateProfileIntA("window", key, def, g_ini); }
static void ini_set(const char *key, int v) {
    char b[16]; sprintf(b, "%d", v); WritePrivateProfileStringA("window", key, b, g_ini);
}

// ---------------------------------------------------------------------------------------------------------------
// Detournement d'imports (IAT)

static void *patch_iat(HMODULE mod, const char *dll, const char *fn, void *repl) {
    BYTE *base = (BYTE *)mod;
    IMAGE_NT_HEADERS *nt = (IMAGE_NT_HEADERS *)(base + ((IMAGE_DOS_HEADER *)base)->e_lfanew);
    IMAGE_DATA_DIRECTORY d = nt->OptionalHeader.DataDirectory[IMAGE_DIRECTORY_ENTRY_IMPORT];
    if (!d.VirtualAddress) return NULL;
    for (IMAGE_IMPORT_DESCRIPTOR *imp = (void *)(base + d.VirtualAddress); imp->Name; imp++) {
        if (lstrcmpiA((char *)base + imp->Name, dll)) continue;
        IMAGE_THUNK_DATA *names = (void *)(base + (imp->OriginalFirstThunk ? imp->OriginalFirstThunk : imp->FirstThunk));
        IMAGE_THUNK_DATA *addrs = (void *)(base + imp->FirstThunk);
        for (; names->u1.AddressOfData; names++, addrs++) {
            if (IMAGE_SNAP_BY_ORDINAL(names->u1.Ordinal)) continue;
            IMAGE_IMPORT_BY_NAME *n = (void *)(base + names->u1.AddressOfData);
            if (strcmp((char *)n->Name, fn)) continue;
            void *old = (void *)addrs->u1.Function;
            DWORD p; VirtualProtect(&addrs->u1.Function, sizeof(void *), PAGE_READWRITE, &p);
            addrs->u1.Function = (DWORD_PTR)repl;
            VirtualProtect(&addrs->u1.Function, sizeof(void *), p, &p);
            return old;
        }
    }
    return NULL;
}

static void hook_vtbl(void **vt, int i, void *h, void *orig) {
    DWORD p; VirtualProtect(&vt[i], sizeof(void *), PAGE_EXECUTE_READWRITE, &p);
    *(void **)orig = vt[i]; vt[i] = h;
    VirtualProtect(&vt[i], sizeof(void *), p, &p);
}

// ---------------------------------------------------------------------------------------------------------------
// Etat

static HWND g_hwnd;                 // fenetre du jeu (classe techland_game_class)
static WNDPROC g_engine_proc;       // sa procedure d'origine
static int g_w = 1024, g_h = 768;   // resolution de rendu du moteur
static int g_fullscreen;            // plein ecran sans bord
static int g_sizemove;              // deplacement ou redimensionnement a la souris en cours
static int g_creating;              // pendant la creation de la fenetre (pas d'enregistrement)
static int g_debug;                 // winfix.ini [window] debug=1 : journal detaille (souris, viewports)
static int g_hd;                    // haute definition (winfix.ini hd=1, par defaut)
static int g_on;                    // winfix actif (sinon le DLL ne fait que passer DirectInput, souris d'origine)
static int g_orig_fs = -1;          // Fullscreen() d'origine de VideoSettings.scr (-1 : inconnu)
static WINDOWPLACEMENT g_wp = { sizeof(WINDOWPLACEMENT) };  // placement fenetre a restaurer en sortant du plein ecran
static volatile LONG g_resync = 1;  // recaler le curseur du jeu au prochain sondage
static const DWORD WIN_STYLE = WS_OVERLAPPEDWINDOW | WS_CLIPSIBLINGS | WS_CLIPCHILDREN;
static const DWORD FS_STYLE = WS_POPUP | WS_CLIPSIBLINGS | WS_CLIPCHILDREN;

// Rectangle (repere client, origine en haut a gauche) ou l'image du jeu est affichee.
static void image_rect(RECT *out) {
    RECT c; GetClientRect(g_hwnd, &c);
    int cw = c.right, ch = c.bottom;
    double s = (double)cw / g_w < (double)ch / g_h ? (double)cw / g_w : (double)ch / g_h;
    int dw = (int)floor(g_w * s + 0.5), dh = (int)floor(g_h * s + 0.5);
    if (dw > cw) dw = cw;
    if (dh > ch) dh = ch;
    out->left = (cw - dw) / 2; out->top = (ch - dh) / 2;
    out->right = out->left + dw; out->bottom = out->top + dh;
}

// ---------------------------------------------------------------------------------------------------------------
// Fenetre

static void save_placement(void) {
    if (!g_hwnd || g_creating) return;
    WINDOWPLACEMENT wp = { sizeof(wp) };
    if (g_fullscreen) wp = g_wp; else GetWindowPlacement(g_hwnd, &wp);
    RECT r = wp.rcNormalPosition;
    if (r.right - r.left < 100) return;
    ini_set("x", r.left); ini_set("y", r.top); ini_set("w", r.right - r.left); ini_set("h", r.bottom - r.top);
    ini_set("maximized", wp.showCmd == SW_SHOWMAXIMIZED || (wp.flags & WPF_RESTORETOMAXIMIZED));
    ini_set("fullscreen", g_fullscreen);
}

static void set_fullscreen(int on) {
    if (!g_hwnd) return;
    if (on && !g_fullscreen) {
        g_wp.length = sizeof(g_wp);
        GetWindowPlacement(g_hwnd, &g_wp);
        MONITORINFO mi = { sizeof(mi) };
        GetMonitorInfoA(MonitorFromWindow(g_hwnd, MONITOR_DEFAULTTONEAREST), &mi);
        g_fullscreen = 1;
        SetWindowLongA(g_hwnd, GWL_STYLE, FS_STYLE | WS_VISIBLE);
        SetWindowPos(g_hwnd, HWND_TOP, mi.rcMonitor.left, mi.rcMonitor.top, mi.rcMonitor.right - mi.rcMonitor.left,
                     mi.rcMonitor.bottom - mi.rcMonitor.top, SWP_FRAMECHANGED | SWP_NOOWNERZORDER | SWP_SHOWWINDOW);
    } else if (!on && g_fullscreen) {
        g_fullscreen = 0;
        SetWindowLongA(g_hwnd, GWL_STYLE, WIN_STYLE | WS_VISIBLE);
        g_wp.length = sizeof(g_wp);
        SetWindowPlacement(g_hwnd, &g_wp);
        SetWindowPos(g_hwnd, NULL, 0, 0, 0, 0, SWP_NOMOVE | SWP_NOSIZE | SWP_NOZORDER | SWP_NOOWNERZORDER | SWP_FRAMECHANGED);
    }
    g_resync = 1;
    save_placement();
    L("plein ecran : %d", g_fullscreen);
}

static LRESULT CALLBACK wnd_proc(HWND h, UINT m, WPARAM wp, LPARAM lp) {
    switch (m) {
    case WM_SETCURSOR:
        // Le jeu dessine son propre curseur : cacher celui de Windows sur la zone de jeu quand le jeu a la main.
        if (LOWORD(lp) == HTCLIENT && GetForegroundWindow() == h) { SetCursor(NULL); return TRUE; }
        break;
    case WM_SYSKEYDOWN:
        if (wp == VK_RETURN && (lp & (1 << 29)) && !(lp & (1 << 30))) { set_fullscreen(!g_fullscreen); return 0; }
        break;
    case WM_KEYDOWN:
        if (wp == VK_F11 && !(lp & (1 << 30))) { set_fullscreen(!g_fullscreen); return 0; }
        break;
    case WM_SYSCOMMAND:
        // Alt ou F10 ouvriraient le menu systeme et figeraient le jeu.
        if ((wp & 0xFFF0) == SC_KEYMENU) return 0;
        if ((wp & 0xFFF0) == SC_MAXIMIZE && g_fullscreen) return 0;
        break;
    case WM_GETMINMAXINFO: {
        MINMAXINFO *mm = (MINMAXINFO *)lp;
        RECT r = { 0, 0, 320, 240 };
        AdjustWindowRect(&r, WIN_STYLE, FALSE);
        mm->ptMinTrackSize.x = r.right - r.left; mm->ptMinTrackSize.y = r.bottom - r.top;
        return 0;
    }
    case WM_DPICHANGED: {
        RECT *r = (RECT *)lp;
        if (!g_fullscreen) SetWindowPos(h, NULL, r->left, r->top, r->right - r->left, r->bottom - r->top, SWP_NOZORDER | SWP_NOACTIVATE);
        g_resync = 1;
        return 0;
    }
    case WM_SIZE:
        g_resync = 1;
        // agrandir / restaurer par les boutons (un glisser du bord est enregistre a WM_EXITSIZEMOVE)
        if (!g_sizemove && (wp == SIZE_MAXIMIZED || wp == SIZE_RESTORED)) {
            L("taille %dx%d (%s)", LOWORD(lp), HIWORD(lp), wp == SIZE_MAXIMIZED ? "agrandie" : "normale");
            save_placement();
        }
        break;
    case WM_ACTIVATEAPP:
        g_resync = 1;
        break;
    case WM_ENTERSIZEMOVE:
        g_sizemove = 1;
        break;
    case WM_EXITSIZEMOVE:
        g_sizemove = 0;
        save_placement();
        g_resync = 1;
        break;
    case WM_CLOSE:
    case WM_DESTROY:
        save_placement();
        break;
    case WM_ERASEBKGND:
        return 1;
    }
    return CallWindowProcA(g_engine_proc, h, m, wp, lp);
}

// Taille de depart en fenetre : 85 % de la zone de travail, en 4:3.
static void default_window_rect(RECT *out) {
    RECT wa; SystemParametersInfoA(SPI_GETWORKAREA, 0, &wa, 0);
    int ww = wa.right - wa.left, wh = wa.bottom - wa.top;
    int ch = wh * 85 / 100, cw = ch * 4 / 3;
    if (cw > ww * 85 / 100) { cw = ww * 85 / 100; ch = cw * 3 / 4; }
    RECT r = { 0, 0, cw, ch };
    AdjustWindowRect(&r, WIN_STYLE, FALSE);
    int w = r.right - r.left, hh = r.bottom - r.top;
    out->left = wa.left + (ww - w) / 2; out->top = wa.top + (wh - hh) / 2;
    out->right = out->left + w; out->bottom = out->top + hh;
}

static HWND (WINAPI *o_CreateWindowExA)(DWORD, LPCSTR, LPCSTR, DWORD, int, int, int, int, HWND, HMENU, HINSTANCE, LPVOID);
static HWND WINAPI h_CreateWindowExA(DWORD ex, LPCSTR cls, LPCSTR name, DWORD st, int x, int y, int w, int h, HWND p,
                                     HMENU m, HINSTANCE i, LPVOID lp) {
    if (!HIWORD(cls) || strcmp(cls, "techland_game_class"))
        return o_CreateWindowExA(ex, cls, name, st, x, y, w, h, p, m, i, lp);

    // Resolution voulue par le moteur : taille demandee moins le cadre de son style.
    int asked_fs = !(st & WS_CAPTION);
    RECT fr = { 0, 0, 0, 0 };
    AdjustWindowRectEx(&fr, st, FALSE, ex);
    int cw = w - (fr.right - fr.left), ch = h - (fr.bottom - fr.top);
    if (cw < 320 || ch < 240) { cw = w; ch = h; }
    // Le moteur calcule son cadre a sa facon : on se cale sur la plus grande des resolutions du jeu qui y entre.
    static const int modes[][2] = { { 1024, 768 }, { 800, 600 }, { 640, 480 } };
    g_w = cw; g_h = ch;
    for (int k = 0; k < 3; k++)
        if (modes[k][0] <= cw + 2 && modes[k][1] <= ch + 2) { g_w = modes[k][0]; g_h = modes[k][1]; break; }
    L("le moteur cree sa fenetre : %dx%d, plein ecran demande : %d", g_w, g_h, asked_fs);

    // Placement retenu, sinon taille par defaut.
    RECT r;
    int rw = ini_get("w", 0), rh = ini_get("h", 0);
    if (rw >= 200 && rh >= 150) {
        r.left = ini_get("x", 0); r.top = ini_get("y", 0); r.right = r.left + rw; r.bottom = r.top + rh;
        // fenetre hors de tout ecran (ecran debranche) : revenir au defaut
        if (!MonitorFromRect(&r, MONITOR_DEFAULTTONULL)) default_window_rect(&r);
    } else {
        default_window_rect(&r);
    }
    // Premier lancement : le mode voulu par les reglages du jeu (avant que la haute definition y mette Fullscreen()).
    int fs = ini_get("fullscreen", g_orig_fs >= 0 ? g_orig_fs : asked_fs);
    int maxi = ini_get("maximized", 0);

    HWND hw = o_CreateWindowExA(ex & ~WS_EX_TOPMOST, cls, name, WIN_STYLE, r.left, r.top, r.right - r.left,
                                r.bottom - r.top, p, m, i, lp);
    if (!hw) return hw;
    g_hwnd = hw;
    g_fullscreen = 0;
    g_creating = 1;
    g_engine_proc = (WNDPROC)SetWindowLongPtrA(hw, GWLP_WNDPROC, (LONG_PTR)wnd_proc);
    g_wp.length = sizeof(g_wp);
    GetWindowPlacement(hw, &g_wp);
    if (maxi) g_wp.showCmd = SW_SHOWMAXIMIZED;
    ShowWindow(hw, maxi ? SW_SHOWMAXIMIZED : SW_SHOW);
    if (fs) set_fullscreen(1);
    g_creating = 0;
    g_resync = 1;
    L("fenetre %s, plein ecran %d", maxi ? "agrandie" : "normale", g_fullscreen);
    return hw;
}

// Mode d'ecran que le moteur croit avoir mis (0 = celui du bureau).
static int g_mode_w, g_mode_h;

// ---------------------------------------------------------------------------------------------------------------
// Data\VideoSettings.scr : en haute definition, le moteur doit se croire en plein ecran (c'est seulement la qu'il
// demande la taille de l'ecran). On ajoute Fullscreen() avant qu'il lise le fichier, et on remet le fichier comme il
// etait quand le jeu se ferme (il y enregistre la taille annoncee). Les valeurs d'origine sont aussi notees dans
// winfix.ini, pour etre remises au lancement suivant si le jeu a ete tue.

static char g_video[MAX_PATH];
static int g_orig_rw, g_orig_rh;     // Resolution() d'origine du fichier

static char *read_file(const char *p, long *len) {
    FILE *f = fopen(p, "rb");
    if (!f) return NULL;
    fseek(f, 0, SEEK_END); *len = ftell(f); fseek(f, 0, SEEK_SET);
    char *b = malloc(*len + 1);
    if (b && fread(b, 1, *len, f) != (size_t)*len) { free(b); b = NULL; }
    fclose(f);
    if (b) b[*len] = 0;
    return b;
}

// Reecrit VideoSettings.scr : Resolution(rw,rh) sur la ligne active (si rw > 0), ligne Fullscreen() presente ou non.
static void write_video(int fs, int rw, int rh) {
    long len; char *b = read_file(g_video, &len);
    if (!b) return;
    FILE *f = fopen(g_video, "wb");
    if (!f) { free(b); return; }
    int fs_done = 0;
    for (char *line = b; *line; ) {
        char *end = strchr(line, '\n');
        size_t n = end ? (size_t)(end - line + 1) : strlen(line);
        if (!strncmp(line, "Resolution(", 11) && rw > 0) {
            fprintf(f, "Resolution(%d,%d)\r\n", rw, rh);
        } else if (!strncmp(line, "Fullscreen()", 12) || !strncmp(line, "//Fullscreen()", 14)) {
            // en fenetre, le jeu ecrit le fichier sans ligne Fullscreen() : on fait de meme
            if (!fs_done && fs) fputs("Fullscreen()\r\n", f);
            fs_done = 1;
        } else {
            fwrite(line, 1, n, f);
        }
        line += n;
    }
    if (!fs_done && fs) fputs("Fullscreen()\r\n", f);
    fclose(f);
    free(b);
}

static void video_prepare(void) {
    long len; char *b = read_file(g_video, &len);
    if (!b) { g_hd = 0; return; }
    int fs = 0, rw = 0, rh = 0;
    for (char *line = b; line && *line; line = strchr(line, '\n') ? strchr(line, '\n') + 1 : NULL) {
        if (!strncmp(line, "Fullscreen()", 12)) fs = 1;
        if (!strncmp(line, "Resolution(", 11)) sscanf(line + 11, "%d,%d", &rw, &rh);
    }
    free(b);
    if (ini_get("pending", 0)) {   // le jeu precedent n'a pas pu remettre le fichier
        fs = ini_get("orig_fullscreen", fs); rw = ini_get("orig_w", rw); rh = ini_get("orig_h", rh);
    }
    g_orig_fs = fs; g_orig_rw = rw; g_orig_rh = rh;
    ini_set("orig_fullscreen", fs); ini_set("orig_w", rw); ini_set("orig_h", rh); ini_set("pending", 1);
    if (!fs) write_video(1, 0, 0);
    L("VideoSettings : plein ecran %d, %dx%d (mis en plein ecran pour la haute definition)", fs, rw, rh);
}

static void video_restore(void) {
    if (!g_hd || g_orig_fs < 0) return;
    write_video(g_orig_fs, g_orig_rw, g_orig_rh);
    ini_set("pending", 0);
}

static LONG WINAPI h_ChangeDisplaySettingsA(DEVMODEA *dm, DWORD f) {
    // Jamais de changement de mode d'ecran : le plein ecran est une fenetre sans bord. Le moteur doit pourtant
    // croire que l'ecran a la taille demandee (voir h_GetDeviceCaps).
    if (dm && (dm->dmFields & DM_PELSWIDTH) && dm->dmPelsWidth >= 320) {
        g_mode_w = dm->dmPelsWidth; g_mode_h = dm->dmPelsHeight;
        // Haute definition : le moteur dessine a la taille d'ecran qu'on lui annonce. On lui donne la plus grande
        // taille 4:3 qui tient dans l'ecran (1920x1440 sur un 2560x1440) : image nette, interface non deformee.
        if (g_hd) {
            MONITORINFO mi = { sizeof(mi) };
            HMONITOR mon = g_hwnd ? MonitorFromWindow(g_hwnd, MONITOR_DEFAULTTONEAREST) : MonitorFromPoint((POINT){ 0, 0 }, MONITOR_DEFAULTTOPRIMARY);
            GetMonitorInfoA(mon, &mi);
            int sw = mi.rcMonitor.right - mi.rcMonitor.left, sh = mi.rcMonitor.bottom - mi.rcMonitor.top;
            int rh = sh, rw = sh * 4 / 3;
            if (rw > sw) { rw = sw; rh = sw * 3 / 4; }
            if (rw > g_mode_w) { g_mode_w = rw & ~3; g_mode_h = rh & ~3; }
        }
        L("changement de mode simule : %lux%lu demande, %dx%d annonce", dm->dmPelsWidth, dm->dmPelsHeight, g_mode_w, g_mode_h);
    } else if (!dm) {
        g_mode_w = g_mode_h = 0;
    }
    return DISP_CHANGE_SUCCESSFUL;
}

// En plein ecran, le moteur prend la taille de l'ecran (HORZRES/VERTRES) pour son viewport et l'enregistre dans
// Resolution() de VideoSettings.scr : on lui rend celle du mode simule.
static int (WINAPI *o_GetDeviceCaps)(HDC, int);
static int WINAPI h_GetDeviceCaps(HDC dc, int i) {
    int r = o_GetDeviceCaps(dc, i);
    if (g_debug && (i == HORZRES || i == VERTRES)) L("moteur GetDeviceCaps(%d) = %d (simule %dx%d)", i, r, g_mode_w, g_mode_h);
    if (g_mode_w && (i == HORZRES || i == DESKTOPHORZRES)) return g_mode_w;
    if (g_mode_h && (i == VERTRES || i == DESKTOPVERTRES)) return g_mode_h;
    return r;
}

static BOOL (WINAPI *o_SetWindowPos)(HWND, HWND, int, int, int, int, UINT);
static BOOL WINAPI h_SetWindowPos(HWND w, HWND a, int x, int y, int cx, int cy, UINT f) {
    if (w && w == g_hwnd) return TRUE;   // le moteur ne place plus sa fenetre
    return o_SetWindowPos(w, a, x, y, cx, cy, f);
}

static BOOL (WINAPI *o_DestroyWindow)(HWND);
static BOOL WINAPI h_DestroyWindow(HWND w) {
    if (w && w == g_hwnd) { save_placement(); g_hwnd = NULL; }
    return o_DestroyWindow(w);
}

// ---------------------------------------------------------------------------------------------------------------
// OpenGL : rendu hors ecran puis mise a l'echelle

#define GL_FRAMEBUFFER_X 0x8D40
#define GL_READ_FRAMEBUFFER_X 0x8CA8
#define GL_DRAW_FRAMEBUFFER_X 0x8CA9
#define GL_RENDERBUFFER_X 0x8D41
#define GL_COLOR_ATTACHMENT0_X 0x8CE0
#define GL_DEPTH_ATTACHMENT_X 0x8D00
#define GL_STENCIL_ATTACHMENT_X 0x8D20
#define GL_DEPTH24_STENCIL8_X 0x88F0
#define GL_FRAMEBUFFER_COMPLETE_X 0x8CD5
#define GL_FRAMEBUFFER_BINDING_X 0x8CA6

typedef void (APIENTRY *PGEN)(GLsizei, GLuint *);
typedef void (APIENTRY *PBIND)(GLenum, GLuint);
typedef void (APIENTRY *PRBSTORAGE)(GLenum, GLenum, GLsizei, GLsizei);
typedef void (APIENTRY *PFBRB)(GLenum, GLenum, GLenum, GLuint);
typedef GLenum (APIENTRY *PCHECK)(GLenum);
typedef void (APIENTRY *PBLIT)(GLint, GLint, GLint, GLint, GLint, GLint, GLint, GLint, GLbitfield, GLenum);
typedef void (APIENTRY *PDEL)(GLsizei, const GLuint *);

static struct {
    int tried, ok;
    PGEN GenFramebuffers, GenRenderbuffers;
    PBIND BindFramebuffer, BindRenderbuffer;
    PRBSTORAGE RenderbufferStorage;
    PFBRB FramebufferRenderbuffer;
    PCHECK CheckFramebufferStatus;
    PBLIT BlitFramebuffer;
    PDEL DeleteFramebuffers, DeleteRenderbuffers;
} X;

// Le FBO n'existe que pour le contexte de la fenetre du jeu. Sur NVIDIA, le moteur dessine aussi dans un pbuffer
// (WGL_ARB_pbuffer, 1024x1024) avec un autre contexte, a chaque image : celui-la ne doit pas etre touche (voir
// notes/nvidia.md). Avant, chaque passage d'un contexte a l'autre recreait un FBO 1440x1080 sans liberer l'ancien.
static HGLRC g_ctx;                 // contexte de la fenetre, pour lequel le FBO existe
static int g_win_cur;               // le contexte courant dessine dans la fenetre (pas dans un pbuffer)
static GLuint g_fbo, g_rb_color, g_rb_depth;
static int g_fbo_w, g_fbo_h;
static int g_fbo_failed;
static int g_frame_vw, g_frame_vh, g_small_frames;   // plus grand viewport plein cadre de l'image en cours

static PROC (WINAPI *o_wglGetProcAddress)(LPCSTR);
static BOOL (WINAPI *o_wglMakeCurrent)(HDC, HGLRC);
static BOOL (WINAPI *o_wglDeleteContext)(HGLRC);
static BOOL (WINAPI *o_wglSwapBuffers)(HDC);
static BOOL (WINAPI *o_SwapBuffers)(HDC);
static void (APIENTRY *o_glDrawBuffer)(GLenum);
static void (APIENTRY *o_glReadBuffer)(GLenum);

static void *glx(const char *core, const char *ext) {
    void *p = (void *)o_wglGetProcAddress(core);
    if (!p || p == (void *)1 || p == (void *)2 || p == (void *)3 || p == (void *)-1) p = (void *)o_wglGetProcAddress(ext);
    if (p == (void *)1 || p == (void *)2 || p == (void *)3 || p == (void *)-1) p = NULL;
    return p;
}

static int load_fbo_ext(void) {
    if (X.tried) return X.ok;
    X.tried = 1;
    if (!o_wglGetProcAddress) {
        HMODULE gl = GetModuleHandleA("opengl32.dll");
        if (gl) o_wglGetProcAddress = (void *)GetProcAddress(gl, "wglGetProcAddress");
        if (!o_wglGetProcAddress) return 0;
    }
    X.GenFramebuffers = glx("glGenFramebuffers", "glGenFramebuffersEXT");
    X.GenRenderbuffers = glx("glGenRenderbuffers", "glGenRenderbuffersEXT");
    X.BindFramebuffer = glx("glBindFramebuffer", "glBindFramebufferEXT");
    X.BindRenderbuffer = glx("glBindRenderbuffer", "glBindRenderbufferEXT");
    X.RenderbufferStorage = glx("glRenderbufferStorage", "glRenderbufferStorageEXT");
    X.FramebufferRenderbuffer = glx("glFramebufferRenderbuffer", "glFramebufferRenderbufferEXT");
    X.CheckFramebufferStatus = glx("glCheckFramebufferStatus", "glCheckFramebufferStatusEXT");
    X.BlitFramebuffer = glx("glBlitFramebuffer", "glBlitFramebufferEXT");
    X.DeleteFramebuffers = glx("glDeleteFramebuffers", "glDeleteFramebuffersEXT");
    X.DeleteRenderbuffers = glx("glDeleteRenderbuffers", "glDeleteRenderbuffersEXT");
    X.ok = X.GenFramebuffers && X.GenRenderbuffers && X.BindFramebuffer && X.BindRenderbuffer && X.RenderbufferStorage &&
           X.FramebufferRenderbuffer && X.CheckFramebufferStatus && X.BlitFramebuffer && X.DeleteFramebuffers &&
           X.DeleteRenderbuffers;
    L("framebuffers hors ecran : %s (%s)", X.ok ? "disponibles" : "INDISPONIBLES", (const char *)glGetString(GL_RENDERER));
    return X.ok;
}

static void destroy_fbo(void) {
    if (g_fbo) {
        X.BindFramebuffer(GL_FRAMEBUFFER_X, 0);
        X.DeleteFramebuffers(1, &g_fbo);
        X.DeleteRenderbuffers(1, &g_rb_color);
        X.DeleteRenderbuffers(1, &g_rb_depth);
    }
    g_fbo = g_rb_color = g_rb_depth = 0;
    g_fbo_w = g_fbo_h = 0;
}

static int on_window(void) { return g_win_cur && g_ctx && wglGetCurrentContext() == g_ctx; }

// Cree (ou recree a la bonne taille) le FBO du contexte de la fenetre et l'attache. Rien pour un autre contexte.
static void ensure_fbo(void) {
    if (!on_window() || g_fbo_failed || !load_fbo_ext()) return;
    if (g_fbo && g_fbo_w == g_w && g_fbo_h == g_h) return;
    destroy_fbo();
    X.GenFramebuffers(1, &g_fbo);
    X.GenRenderbuffers(1, &g_rb_color);
    X.GenRenderbuffers(1, &g_rb_depth);
    X.BindRenderbuffer(GL_RENDERBUFFER_X, g_rb_color);
    X.RenderbufferStorage(GL_RENDERBUFFER_X, GL_RGBA8, g_w, g_h);
    X.BindRenderbuffer(GL_RENDERBUFFER_X, g_rb_depth);
    X.RenderbufferStorage(GL_RENDERBUFFER_X, GL_DEPTH24_STENCIL8_X, g_w, g_h);
    X.BindRenderbuffer(GL_RENDERBUFFER_X, 0);
    X.BindFramebuffer(GL_FRAMEBUFFER_X, g_fbo);
    X.FramebufferRenderbuffer(GL_FRAMEBUFFER_X, GL_COLOR_ATTACHMENT0_X, GL_RENDERBUFFER_X, g_rb_color);
    X.FramebufferRenderbuffer(GL_FRAMEBUFFER_X, GL_DEPTH_ATTACHMENT_X, GL_RENDERBUFFER_X, g_rb_depth);
    X.FramebufferRenderbuffer(GL_FRAMEBUFFER_X, GL_STENCIL_ATTACHMENT_X, GL_RENDERBUFFER_X, g_rb_depth);
    GLenum st = X.CheckFramebufferStatus(GL_FRAMEBUFFER_X);
    if (st != GL_FRAMEBUFFER_COMPLETE_X) {
        L("framebuffer incomplet (%x) : rendu direct sans mise a l'echelle", st);
        destroy_fbo();
        g_fbo_failed = 1;
        return;
    }
    g_fbo_w = g_w; g_fbo_h = g_h;
    if (o_glDrawBuffer) o_glDrawBuffer(GL_COLOR_ATTACHMENT0_X);
    if (o_glReadBuffer) o_glReadBuffer(GL_COLOR_ATTACHMENT0_X);
    glViewport(0, 0, g_w, g_h);
    L("framebuffer de rendu %dx%d", g_w, g_h);
}

// Copie l'image du FBO dans la fenetre, a l'echelle, avant l'echange des tampons.
static void present(void) {
    if (!g_fbo || !on_window() || !g_hwnd) return;
    RECT c; GetClientRect(g_hwnd, &c);
    if (c.right <= 0 || c.bottom <= 0) return;   // reduite
    RECT ir; image_rect(&ir);
    GLboolean sc = glIsEnabled(GL_SCISSOR_TEST);
    GLfloat cc[4]; glGetFloatv(GL_COLOR_CLEAR_VALUE, cc);
    GLboolean cm[4]; glGetBooleanv(GL_COLOR_WRITEMASK, cm);
    if (sc) glDisable(GL_SCISSOR_TEST);
    glColorMask(1, 1, 1, 1);
    X.BindFramebuffer(GL_DRAW_FRAMEBUFFER_X, 0);
    X.BindFramebuffer(GL_READ_FRAMEBUFFER_X, g_fbo);
    if (o_glDrawBuffer) o_glDrawBuffer(GL_BACK);
    glClearColor(0, 0, 0, 1);
    glClear(GL_COLOR_BUFFER_BIT);
    // origine OpenGL en bas a gauche
    int y0 = c.bottom - ir.bottom, y1 = c.bottom - ir.top;
    X.BlitFramebuffer(0, 0, g_w, g_h, ir.left, y0, ir.right, y1, GL_COLOR_BUFFER_BIT,
                      (ir.right - ir.left == g_w && ir.bottom - ir.top == g_h) ? GL_NEAREST : GL_LINEAR);
    glClearColor(cc[0], cc[1], cc[2], cc[3]);
    glColorMask(cm[0], cm[1], cm[2], cm[3]);
    if (sc) glEnable(GL_SCISSOR_TEST);
}

static void after_swap(void) {
    if (!on_window()) return;
    if (!g_fbo) { ensure_fbo(); return; }
    if (g_frame_vw && (g_frame_vw < g_w || g_frame_vh < g_h)) {
        if (++g_small_frames >= 3) { g_w = g_frame_vw; g_h = g_frame_vh; g_small_frames = 0; g_resync = 1; }
    } else {
        g_small_frames = 0;
    }
    g_frame_vw = g_frame_vh = 0;
    ensure_fbo();   // la resolution a peut-etre change
    if (!g_fbo) return;
    X.BindFramebuffer(GL_FRAMEBUFFER_X, g_fbo);
    if (o_glDrawBuffer) o_glDrawBuffer(GL_COLOR_ATTACHMENT0_X);
    if (o_glReadBuffer) o_glReadBuffer(GL_COLOR_ATTACHMENT0_X);
}

static int g_in_swap;
static BOOL WINAPI h_SwapBuffers(HDC dc) {
    if (g_in_swap) return o_SwapBuffers(dc);
    g_in_swap = 1;
    present();
    BOOL r = o_SwapBuffers(dc);
    after_swap();
    g_in_swap = 0;
    return r;
}
static BOOL WINAPI h_wglSwapBuffers(HDC dc) {
    if (g_in_swap) return o_wglSwapBuffers(dc);
    g_in_swap = 1;
    present();
    BOOL r = o_wglSwapBuffers(dc);
    after_swap();
    g_in_swap = 0;
    return r;
}
static BOOL WINAPI h_wglMakeCurrent(HDC dc, HGLRC rc) {
    BOOL r = o_wglMakeCurrent(dc, rc);
    if (!r) return r;
    // Le contexte peut etre rendu courant pendant CreateWindowExA (WM_CREATE), avant que g_hwnd soit connu.
    HWND w = rc && dc ? WindowFromDC(dc) : NULL;
    char cls[32] = "";
    if (w && !g_hwnd) GetClassNameA(w, cls, sizeof cls);
    int win = w && (w == g_hwnd || !strcmp(cls, "techland_game_class"));
    if (g_debug) {
        static int c;
        if (c < 40) { c++; L("wglMakeCurrent dc %p contexte %p : %s", dc, rc, win ? "fenetre" : rc ? "autre (pbuffer)" : "aucun"); }
    }
    if (win && rc != g_ctx) {
        // Nouveau contexte pour la fenetre (le moteur la recree en changeant de resolution). Les objets de l'ancien
        // contexte partent avec lui (h_wglDeleteContext).
        g_ctx = rc; g_fbo = g_rb_color = g_rb_depth = 0; g_fbo_w = g_fbo_h = 0;
    }
    g_win_cur = win;
    if (win) {
        ensure_fbo();
        if (g_fbo) X.BindFramebuffer(GL_FRAMEBUFFER_X, g_fbo);
    } else if (rc && rc == g_ctx && g_fbo) {
        // Contexte de la fenetre sur un autre DC (pbuffer) : le moteur doit y dessiner, pas dans notre FBO.
        X.BindFramebuffer(GL_FRAMEBUFFER_X, 0);
    }
    return r;
}
static BOOL WINAPI h_wglDeleteContext(HGLRC rc) {
    if (rc == g_ctx) {
        if (wglGetCurrentContext() == rc) destroy_fbo();
        g_ctx = NULL; g_win_cur = 0; g_fbo = g_rb_color = g_rb_depth = 0; g_fbo_w = g_fbo_h = 0;
    }
    return o_wglDeleteContext(rc);
}
static GLenum map_buffer(GLenum m) {
    if (g_fbo && on_window() &&
        (m == GL_BACK || m == GL_FRONT || m == GL_BACK_LEFT || m == GL_FRONT_LEFT || m == GL_FRONT_AND_BACK))
        return GL_COLOR_ATTACHMENT0_X;
    return m;
}
static void APIENTRY h_glDrawBuffer(GLenum m) { o_glDrawBuffer(map_buffer(m)); }
static void APIENTRY h_glReadBuffer(GLenum m) { o_glReadBuffer(map_buffer(m)); }

static void (APIENTRY *o_glViewport)(GLint, GLint, GLsizei, GLsizei);
// La taille de rendu du moteur est celle de ses viewports plein cadre (0,0,l,h) : elle suit Resolution() de
// VideoSettings.scr, pas forcement la taille de sa fenetre. L'image cachee grandit tout de suite, et ne retrecit
// qu'apres quelques images plus petites.
static void APIENTRY h_glViewport(GLint x, GLint y, GLsizei w, GLsizei h) {
    static int c;
    if (g_debug && c < 40) { c++; L("glViewport %d,%d %dx%d (fbo %dx%d)", x, y, w, h, g_fbo_w, g_fbo_h); }
    if (x == 0 && y == 0 && w >= 320 && h >= 240 && w <= 8192 && h <= 8192 && on_window()) {
        if (w > g_frame_vw) g_frame_vw = w;
        if (h > g_frame_vh) g_frame_vh = h;
        if (g_fbo && (w > g_w || h > g_h)) {
            if (w > g_w) g_w = w;
            if (h > g_h) g_h = h;
            ensure_fbo();
            g_resync = 1;
        }
    }
    o_glViewport(x, y, w, h);
}
static BOOL (WINAPI *o_GetClientRect)(HWND, LPRECT);
static BOOL WINAPI h_GetClientRect(HWND w, LPRECT r) {
    BOOL ok = o_GetClientRect(w, r);
    static int c;
    if (g_debug && c < 40 && w == g_hwnd) { c++; L("moteur GetClientRect -> %ldx%ld", r->right, r->bottom); }
    return ok;
}

// Journal (debug=1) des extensions WGL que le moteur demande et de leurs appels : pbuffer, buffer_region (voir
// notes/nvidia.md). Les appels sont passes tels quels.
static HANDLE (WINAPI *o_wglCreatePbufferARB)(HDC, int, int, int, const int *);
static HANDLE WINAPI h_wglCreatePbufferARB(HDC dc, int fmt, int w, int h, const int *a) {
    HANDLE r = o_wglCreatePbufferARB(dc, fmt, w, h, a);
    L("moteur wglCreatePbufferARB %dx%d = %p", w, h, r);
    return r;
}
static HANDLE (WINAPI *o_wglCreateBufferRegionARB)(HDC, int, UINT);
static HANDLE WINAPI h_wglCreateBufferRegionARB(HDC dc, int layer, UINT type) {
    HANDLE r = o_wglCreateBufferRegionARB(dc, layer, type);
    L("moteur wglCreateBufferRegionARB type %x = %p", type, r);
    return r;
}
static BOOL (WINAPI *o_wglSaveBufferRegionARB)(HANDLE, int, int, int, int);
static BOOL WINAPI h_wglSaveBufferRegionARB(HANDLE g, int x, int y, int w, int h) {
    static int c;
    if (c < 10) { c++; L("moteur wglSaveBufferRegionARB %d,%d %dx%d", x, y, w, h); }
    return o_wglSaveBufferRegionARB(g, x, y, w, h);
}
static BOOL (WINAPI *o_wglRestoreBufferRegionARB)(HANDLE, int, int, int, int, int, int);
static BOOL WINAPI h_wglRestoreBufferRegionARB(HANDLE g, int x, int y, int w, int h, int sx, int sy) {
    static int c;
    if (c < 10) { c++; L("moteur wglRestoreBufferRegionARB %d,%d %dx%d", x, y, w, h); }
    return o_wglRestoreBufferRegionARB(g, x, y, w, h, sx, sy);
}
static PROC WINAPI h_wglGetProcAddress(LPCSTR n) {
    PROC r = o_wglGetProcAddress(n);
    if (!n || !r || strncmp(n, "wgl", 3)) return r;
    L("moteur wglGetProcAddress(%s) = %p", n, r);
#define WRAP(name) if (!strcmp(n, #name)) { *(PROC *)&o_##name = r; return (PROC)h_##name; }
    WRAP(wglCreatePbufferARB) WRAP(wglCreateBufferRegionARB) WRAP(wglSaveBufferRegionARB) WRAP(wglRestoreBufferRegionARB)
#undef WRAP
    return r;
}

static FARPROC (WINAPI *o_GetProcAddress)(HMODULE, LPCSTR);
#define HOOK(name) if (!strcmp(n, #name)) { *(FARPROC *)&o_##name = r; return (FARPROC)h_##name; }
static FARPROC WINAPI h_GetProcAddress(HMODULE m, LPCSTR n) {
    FARPROC r = o_GetProcAddress(m, n);
    if (r && HIWORD(n)) {
        if (!strcmp(n, "wglGetProcAddress")) {
            *(FARPROC *)&o_wglGetProcAddress = r;
            return g_debug ? (FARPROC)h_wglGetProcAddress : r;
        }
        HOOK(wglMakeCurrent) HOOK(wglDeleteContext) HOOK(wglSwapBuffers) HOOK(glDrawBuffer) HOOK(glReadBuffer)
        HOOK(glViewport)
    }
    return r;
}

// ---------------------------------------------------------------------------------------------------------------
// DirectInput : souris non capturee, curseur du jeu cale sur celui de Windows

static HRESULT (WINAPI *o_DirectInputCreateA)(HINSTANCE, DWORD, LPDIRECTINPUTA *, LPUNKNOWN);
static HRESULT (WINAPI *o_CreateDevice)(void *, REFGUID, void **, LPUNKNOWN);
static HRESULT (WINAPI *o_GetDeviceData)(void *, DWORD, DIDEVICEOBJECTDATA *, DWORD *, DWORD);
static HRESULT (WINAPI *o_SetCooperativeLevel)(void *, HWND, DWORD);
static void **g_dev_vtbl;
static void *g_mouse;
static int g_cur_x, g_cur_y;        // position du curseur du jeu telle que nous l'avons placee
static DWORD g_seq;
static int g_was_inside;

// Unites DirectInput par pixel du jeu : 1 a la sensibilite d'origine (mesure), multiplie par le reglage du moteur.
static float mouse_scale(void) {
    static BYTE *ce;
    if (!ce) ce = (BYTE *)GetModuleHandleA("ChromeEngine.dll");
    if (ce == (BYTE *)0x10000000) {
        BYTE *ctl = *(BYTE **)(ce + 0x386cd0);
        if (ctl) {
            float m = *(float *)(ctl + 0x76c);
            if (m > 0.05f && m < 20.0f) return m;
        }
    }
    return 1.0f;
}

// Le Java place lui-meme le curseur du jeu (GameObject.SetCursorPos) : centre a chaque nouvel ecran de menu
// (CenterCursor), position retenue au retour (SetInitialCursorPos), x bloque pendant qu'on tire une barre de
// defilement (ButtonScrollBar). Sans le savoir, g_cur_x/y restaient sur l'ancienne position et le decalage durait
// jusqu'au prochain recalage : souvent un « mur » en bas ou a droite. La native est enveloppee pour noter la position.
static void (WINAPI *o_SetCursorPosNative)(void **env, void *self, void *vec);
static volatile LONG g_setpos;       // 1 : le Java a place le curseur en g_set_x/y
static volatile float g_set_x, g_set_y;
static void WINAPI h_SetCursorPosNative(void **env, void *self, void *vec) {
    o_SetCursorPosNative(env, self, vec);
    if (!env || !vec) return;
    // Table JNI (jni.h) : 31 GetObjectClass, 94 GetFieldID, 102 GetFloatField. Champs de Vector : fX, fY.
    void **fn = (void **)*env;
    static void *fx, *fy;
    if (!fx || !fy) {
        void *cls = ((void *(WINAPI *)(void **, void *))fn[31])(env, vec);
        if (!cls) return;
        fx = ((void *(WINAPI *)(void **, void *, const char *, const char *))fn[94])(env, cls, "fX", "F");
        fy = ((void *(WINAPI *)(void **, void *, const char *, const char *))fn[94])(env, cls, "fY", "F");
        if (!fx || !fy) { fx = fy = 0; L("SetCursorPos : champs fX/fY introuvables"); return; }
    }
    g_set_x = ((float (WINAPI *)(void **, void *, void *))fn[102])(env, vec, fx);
    g_set_y = ((float (WINAPI *)(void **, void *, void *))fn[102])(env, vec, fy);
    g_setpos = 1;
    if (g_debug) L("Java SetCursorPos %.1f,%.1f", g_set_x, g_set_y);
}

// Les natives de GameObject sont enregistrees dans FUN_1009ffd0 : push <fonction> ; mov ecx,0x102d2740 ; call.
// Celle de SetCursorPos est poussee en 0x100a53dd (empreinte du ChromeEngine.dll du jeu, sha256 96c3db37...).
static void hook_setcursorpos(BYTE *ce) {
    BYTE *push = ce + 0xa53dd;
    DWORD want = (DWORD)(ce + 0x9fad0);
    if (push[0] != 0x68 || *(DWORD *)(push + 1) != want || push[5] != 0xb9) {
        L("attention : enregistrement de SetCursorPos non reconnu, curseur Java non suivi");
        return;
    }
    o_SetCursorPosNative = (void *)want;
    DWORD p; VirtualProtect(push + 1, 4, PAGE_EXECUTE_READWRITE, &p);
    *(DWORD *)(push + 1) = (DWORD)h_SetCursorPosNative;
    VirtualProtect(push + 1, 4, p, &p);
    FlushInstructionCache(GetCurrentProcess(), push, 5);
}

static void put(DIDEVICEOBJECTDATA *d, DWORD *k, DWORD ofs, LONG v) {
    memset(&d[*k], 0, sizeof(d[0]));
    d[*k].dwOfs = ofs; d[*k].dwData = (DWORD)v; d[*k].dwTimeStamp = GetTickCount(); d[*k].dwSequence = ++g_seq;
    (*k)++;
}

static HRESULT WINAPI h_GetDeviceData(void *t, DWORD sz, DIDEVICEOBJECTDATA *d, DWORD *n, DWORD f) {
    if (t != g_mouse || !d || !n || sz != sizeof(DIDEVICEOBJECTDATA) || (f & DIGDD_PEEK) || !g_hwnd)
        return o_GetDeviceData(t, sz, d, n, f);
    DWORD cap = *n;
    if (cap < 8) return o_GetDeviceData(t, sz, d, n, f);
    *n = cap - 4;
    HRESULT r = o_GetDeviceData(t, sz, d, n, f);
    if (FAILED(r)) { g_resync = 1; return r; }

    POINT p; GetCursorPos(&p); ScreenToClient(g_hwnd, &p);
    RECT c; GetClientRect(g_hwnd, &c);
    int inside = GetForegroundWindow() == g_hwnd && PtInRect(&c, p) && !IsIconic(g_hwnd);

    // Garder molette et boutons ; un appui hors de la zone de jeu (barre de titre, bord) n'est pas un clic du jeu.
    DWORD k = 0;
    for (DWORD i = 0; i < *n; i++) {
        DWORD o = d[i].dwOfs;
        if (o == DIMOFS_X || o == DIMOFS_Y) continue;
        if (o >= DIMOFS_BUTTON0 && o <= DIMOFS_BUTTON7 && (d[i].dwData & 0x80) && !inside) continue;
        d[k++] = d[i];
    }

    if (inside) {
        RECT ir; image_rect(&ir);
        int iw = ir.right - ir.left, ih = ir.bottom - ir.top;
        int tx = iw > 0 ? (int)floor((p.x - ir.left) * (double)g_w / iw) : 0;
        int ty = ih > 0 ? (int)floor((p.y - ir.top) * (double)g_h / ih) : 0;
        if (tx < 0) tx = 0;
        if (ty < 0) ty = 0;
        if (tx > g_w - 1) tx = g_w - 1;
        if (ty > g_h - 1) ty = g_h - 1;
        float s = mouse_scale();
        if (!g_was_inside) g_resync = 1;   // la souris revient sur la zone de jeu
        // Recalage : le moteur bloque son curseur a 0, on le plaque donc dans le coin. Il ne retient qu'un mouvement
        // par axe et par lecture : le trajet vers la cible part a la lecture suivante.
        // Une lecture peut etre ignoree par le moteur (juste apres le clic qui donne le focus, en plein ecran) :
        // le plaquage est envoye sur deux lectures de suite.
        static int slam_left;
        LONG big_x = (LONG)((g_w * 4 + 1000) / s), big_y = (LONG)((g_h * 4 + 1000) / s);
        if (g_resync) { g_resync = 0; slam_left = 2; }
        if (InterlockedExchange(&g_setpos, 0) && !slam_left) {
            // Le Java vient de placer le curseur : le prochain mouvement part de la.
            g_cur_x = (int)lroundf(g_set_x); g_cur_y = (int)lroundf(g_set_y);
            if (g_cur_x < 0) g_cur_x = 0;
            if (g_cur_y < 0) g_cur_y = 0;
        }
        if (slam_left) {
            slam_left--;
            put(d, &k, DIMOFS_X, -big_x);
            put(d, &k, DIMOFS_Y, -big_y);
            g_cur_x = g_cur_y = 0;
        } else {
            if (g_debug && (tx != g_cur_x || ty != g_cur_y))
                L("souris client %ld,%ld image %ld,%ld %ldx%ld -> jeu %d,%d", p.x, p.y, ir.left, ir.top, ir.right - ir.left,
                  ir.bottom - ir.top, tx, ty);
            // Au bord gauche ou haut, un grand mouvement vers le bord recale l'axe (le moteur bloque a 0).
            if (tx == 0 && g_cur_x != 0) put(d, &k, DIMOFS_X, -big_x);
            else if (tx != g_cur_x) put(d, &k, DIMOFS_X, (LONG)lroundf((tx - g_cur_x) / s));
            if (ty == 0 && g_cur_y != 0) put(d, &k, DIMOFS_Y, -big_y);
            else if (ty != g_cur_y) put(d, &k, DIMOFS_Y, (LONG)lroundf((ty - g_cur_y) / s));
            g_cur_x = tx; g_cur_y = ty;
        }
    }
    g_was_inside = inside;
    *n = k;
    return DI_OK;
}

static HRESULT WINAPI h_SetCooperativeLevel(void *t, HWND w, DWORD fl) {
    if (t == g_mouse && (fl & DISCL_EXCLUSIVE)) {
        fl = (fl & ~DISCL_EXCLUSIVE) | DISCL_NONEXCLUSIVE;
        L("souris : mode non exclusif");
    }
    return o_SetCooperativeLevel(t, w, fl);
}

static HRESULT WINAPI h_CreateDevice(void *t, REFGUID g, void **dev, LPUNKNOWN u) {
    HRESULT r = o_CreateDevice(t, g, dev, u);
    if (r != DI_OK || !dev || !*dev) return r;
    if (IsEqualGUID(g, &GUID_SysMouse)) g_mouse = *dev;
    // Toutes les interfaces de peripheriques partagent la meme table : on la detourne une fois, en filtrant la souris.
    if (!g_dev_vtbl) {
        g_dev_vtbl = *(void ***)*dev;
        hook_vtbl(g_dev_vtbl, 10, h_GetDeviceData, &o_GetDeviceData);
        hook_vtbl(g_dev_vtbl, 13, h_SetCooperativeLevel, &o_SetCooperativeLevel);
    } else if (*(void ***)*dev != g_dev_vtbl) {
        L("attention : table DirectInput inattendue");
    }
    return r;
}

__declspec(dllexport) HRESULT WINAPI DirectInputCreateA(HINSTANCE h, DWORD v, LPDIRECTINPUTA *out, LPUNKNOWN u) {
    if (!o_DirectInputCreateA) return DIERR_GENERIC;
    HRESULT r = o_DirectInputCreateA(h, v, out, u);
    if (r == DI_OK && out && *out && g_on) {
        static void **vt;
        if (!vt) { vt = *(void ***)*out; hook_vtbl(vt, 3, h_CreateDevice, &o_CreateDevice); }
    }
    return r;
}

// ---------------------------------------------------------------------------------------------------------------

// Une carte NVIDIA (VEN_10DE) parmi les adaptateurs d'affichage, branchee a un ecran ou non (machines a deux cartes).
static int has_nvidia(void) {
    DISPLAY_DEVICEA d;
    for (DWORD i = 0; ; i++) {
        d.cb = sizeof d;
        if (!EnumDisplayDevicesA(NULL, i, &d, 0)) return 0;
        if (strstr(d.DeviceID, "VEN_10DE") || strstr(d.DeviceString, "NVIDIA")) {
            L("adaptateur %s (%s)", d.DeviceString, d.DeviceID);
            return 1;
        }
    }
}

BOOL WINAPI DllMain(HINSTANCE inst, DWORD why, LPVOID res) {
    if (why == DLL_PROCESS_DETACH) {
        video_restore();
        if (g_log) fclose(g_log);
        return TRUE;
    }
    if (why != DLL_PROCESS_ATTACH) return TRUE;
    DisableThreadLibraryCalls(inst);

    char path[MAX_PATH];
    GetModuleFileNameA(inst, path, MAX_PATH);
    char *slash = strrchr(path, '\\');
    strcpy(slash + 1, "winfix.ini");
    strcpy(g_ini, path);
    strcpy(slash + 1, "winfix.log");
    g_log = fopen(path, "w");

    GetSystemDirectoryA(path, MAX_PATH);
    strcat(path, "\\dinput.dll");
    HMODULE real = LoadLibraryA(path);
    if (real) o_DirectInputCreateA = (void *)GetProcAddress(real, "DirectInputCreateA");
    L("winfix 1 : dinput systeme %s", o_DirectInputCreateA ? "charge" : "INTROUVABLE");

    // Numero du processus pour le Rich Presence Discord (ModDiscord.java) : le Java 1.4 ne sait pas le lire.
    GetModuleFileNameA(inst, path, MAX_PATH);
    strcpy(strrchr(path, '\\') + 1, "winfix.pid");
    FILE *fp = fopen(path, "w");
    if (fp) { fprintf(fp, "%lu", GetCurrentProcessId()); fclose(fp); }

    GetModuleFileNameA(inst, g_video, MAX_PATH);
    strcpy(strrchr(g_video, '\\') + 1, "Data\\VideoSettings.scr");
    // Le crash NVIDIA (pbuffer du moteur, notes/nvidia.md) est corrige : la carte n'est plus que notee au journal.
    has_nvidia();
    int off = !ini_get("enabled", 1);
    if (off) L("desactive dans winfix.ini");
    if (off) {
        if (ini_get("pending", 0)) {   // un lancement precedent avec winfix a laisse Fullscreen() dans le fichier
            write_video(ini_get("orig_fullscreen", 0), ini_get("orig_w", 0), ini_get("orig_h", 0));
            ini_set("pending", 0);
            L("VideoSettings remis comme a l'origine");
        }
        return TRUE;
    }
    g_on = 1;
    g_debug = ini_get("debug", 0);
    g_hd = ini_get("hd", 1);
    if (g_hd) video_prepare();

    // Pixels reels de l'ecran, meme avec une mise a l'echelle Windows (sinon image floue et tailles faussees).
    HMODULE u32 = GetModuleHandleA("user32.dll");
    BOOL (WINAPI *dpi)(HANDLE) = (void *)GetProcAddress(u32, "SetProcessDpiAwarenessContext");
    if (dpi) dpi((HANDLE)-4);   // DPI_AWARENESS_CONTEXT_PER_MONITOR_AWARE_V2

    HMODULE ce = GetModuleHandleA("ChromeEngine.dll"), kgl = GetModuleHandleA("KernelGL.dll");
    if (!ce || !kgl) { L("ChromeEngine.dll ou KernelGL.dll absent : rien a faire"); return TRUE; }
    o_CreateWindowExA = patch_iat(ce, "USER32.dll", "CreateWindowExA", h_CreateWindowExA);
    patch_iat(ce, "USER32.dll", "ChangeDisplaySettingsA", h_ChangeDisplaySettingsA);
    o_SetWindowPos = patch_iat(ce, "USER32.dll", "SetWindowPos", h_SetWindowPos);
    o_DestroyWindow = patch_iat(ce, "USER32.dll", "DestroyWindow", h_DestroyWindow);
    o_GetClientRect = patch_iat(ce, "USER32.dll", "GetClientRect", h_GetClientRect);
    o_GetDeviceCaps = patch_iat(ce, "GDI32.dll", "GetDeviceCaps", h_GetDeviceCaps);
    o_GetProcAddress = patch_iat(kgl, "KERNEL32.dll", "GetProcAddress", h_GetProcAddress);
    o_SwapBuffers = patch_iat(kgl, "GDI32.dll", "SwapBuffers", h_SwapBuffers);
    if (!o_CreateWindowExA || !o_GetProcAddress || !o_SwapBuffers) L("attention : imports non trouves");
    hook_setcursorpos((BYTE *)ce);
    return TRUE;
}

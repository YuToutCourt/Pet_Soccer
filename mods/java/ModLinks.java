// [mod] liens du menu principal : icônes site web (ID_SITE) et Discord (ID_DISCORD), voir mods/ui/rework_main_menu.py.
// Ouvre l'adresse dans le navigateur par défaut de Windows (rundll32 url.dll,FileProtocolHandler).
public class ModLinks {
   static final String _SITE = "https://petsoccer.yutoutcourt.ovh";
   // invitation du serveur Discord ; vide = l'icône ouvre le site
   static final String _DISCORD = "https://discord.gg/MKnFpeVgCv";

   static void OpenSite() {
      Open(_SITE);
   }

   static void OpenDiscord() {
      Open(_DISCORD.length() > 0 ? _DISCORD : _SITE);
   }

   static void Open(String sUrl) {
      try {
         Runtime.getRuntime().exec(new String[]{"rundll32", "url.dll,FileProtocolHandler", sUrl});
         GameObject.CrashLog("[mod] lien ouvert : " + sUrl + "\n");
      } catch (Throwable e) {
         GameObject.CrashLog("[mod] lien impossible a ouvrir (" + sUrl + ") : " + e + "\n");
      }
   }
}

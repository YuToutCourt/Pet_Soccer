import java.io.File;
import java.io.FileInputStream;
import java.io.RandomAccessFile;

// [mod] Discord Rich Presence : « Joue à Pet Soccer — Match classé en ligne · 2 - 1 », logos des deux équipes.
// Le client Discord ouvert sur le PC écoute sur le tube nommé \\.\pipe\discord-ipc-N (N = 0..9) : trames
// « opcode (int32 LE), longueur (int32 LE), JSON UTF-8 ». Opcode 0 = poignée de main, 1 = commande, 2 = fermeture.
// Tout le dialogue avec le tube se fait dans un fil à part (une lecture bloquante sur un tube Windows bloquerait aussi
// les écritures du même fichier, d'où un seul fil qui écrit puis lit la réponse). Le fil du jeu calcule seulement
// l'activité voulue (OnFrame, une fois par seconde) ; sans Discord ouvert, le fil réessaie toutes les 20 s, sans bruit.
// Discord exige le numéro du processus du jeu (pid) : le Java 1.4 ne le connaît pas, le dinput.dll (winfix.c) l'écrit
// dans winfix.pid au lancement. Voir notes/discord.md.
public class ModDiscord {
   static final String _CLIENT_ID = "1577800465297580162"; // application Discord (celle du bot)
   static final String[] _LOGO_KEYS = new String[]{
      "bearchester", "bullrusia", "chickena", "dynamo", "frogen", "giraffinaikos", "gorilakov",
      "lions", "panterdam", "sharks", "turtelona", "robots", "pandrid", "tigermund",
      "pingusg", "juvelephantus" // [mod] 3.0 : à ajouter aux ressources de l'application (make_discord_assets.py)
   }; // ressources Rich Presence de l'application, dans l'ordre des animaux (EAnimals)
   static final long _SEND_GAP = 4500L; // Discord limite SET_ACTIVITY à 5 toutes les 20 s
   static final long _RETRY_GAP = 20000L;

   // textes [fr, en, pl]
   static final String[][] _TXT = new String[][]{
      {"Dans les menus", "In the menus", "W menu"},
      {"Menu en ligne", "Online menu", "Menu online"},
      {"Cherche un adversaire (classé)", "Looking for a ranked match", "Szuka przeciwnika (rankingowa)"},
      {"Dans un salon en ligne", "In an online lobby", "W pokoju online"},
      {"Match classé en ligne", "Online ranked match", "Mecz rankingowy online"},
      {"Match en ligne", "Online match", "Mecz online"},
      {"Regarde un match en ligne", "Watching an online match", "Ogląda mecz online"},
      {"Survie, manche ", "Survival, wave ", "Przetrwanie, runda "},
      {"Ligue", "League", "Liga"},
      {"Championnat", "Championship", "Mistrzostwa"},
      {"Match à deux (même PC)", "Two-player match (same PC)", "Mecz dla dwóch (ten sam PC)"},
      {"Match contre l'IA", "Match against the AI", "Mecz z SI"},
      {"Rang : ", "Rank: ", "Ranga: "},
      {"contre ", "vs ", "vs "},
      {"Télécharger le jeu", "Get the game", "Pobierz grę"},
      {"Elo en ligne : ", "Online Elo: ", "Elo online: "}
   };
   static final int _T_MENU = 0;
   static final int _T_ONLINE_MENU = 1;
   static final int _T_QUEUE = 2;
   static final int _T_ROOM = 3;
   static final int _T_RANKED = 4;
   static final int _T_ONLINE = 5;
   static final int _T_WATCH = 6;
   static final int _T_SURVIVAL = 7;
   static final int _T_LEAGUE = 8;
   static final int _T_CHAMP = 9;
   static final int _T_LOCAL2 = 10;
   static final int _T_AI = 11;
   static final int _T_RANK = 12;
   static final int _T_VS = 13;
   static final int _T_BUTTON = 14;
   static final int _T_ONLINE_ELO = 15;

   // fil du jeu
   static long m_nNextCompute = 0L;
   static long m_nSessionStart = 0L;
   static Object m_cLastMatch = null;
   static long m_nMatchStart = 0L;
   static String m_sLastActivity = null;
   static boolean m_bStarted = false;

   // partagé avec le fil Discord
   static volatile String m_sWanted = null; // JSON de l'activité voulue
   static volatile int m_nWantedGen = 0;

   static void OnFrame() {
      try {
         long nNow = System.currentTimeMillis();
         if (nNow < m_nNextCompute) {
            return;
         }

         m_nNextCompute = nNow + 1000L;
         FlushLog();
         if (!m_bStarted) {
            m_bStarted = true;
            m_nSessionStart = nNow;
            GameObject.CrashLog("[mod] Discord : demarrage du fil\n");
            Start();
         }

         String sActivity = BuildActivity(nNow);
         if (!sActivity.equals(m_sLastActivity)) {
            m_sLastActivity = sActivity;
            m_sWanted = sActivity;
            m_nWantedGen++;
         }
      } catch (Throwable e) {
         m_nNextCompute = System.currentTimeMillis() + 10000L;
         GameObject.CrashLog("[mod] Discord : " + e + "\n");
      }
   }

   // le moteur (CrashLog) ne s'appelle que depuis le fil du jeu : le fil Discord passe par ce tampon
   static StringBuffer m_cLog = new StringBuffer();

   static void Log(String s) {
      synchronized (m_cLog) {
         if (m_cLog.length() < 4000) {
            m_cLog.append(s);
         }
      }
   }

   static void FlushLog() {
      String s = null;
      synchronized (m_cLog) {
         if (m_cLog.length() > 0) {
            s = m_cLog.toString();
            m_cLog.setLength(0);
         }
      }

      if (s != null) {
         GameObject.CrashLog(s);
      }
   }

   static String T(int n) {
      int nLang = ModLang.m_nLang;
      return _TXT[n][nLang >= 0 && nLang < 3 ? nLang : 1];
   }

   // ------------------------------------------------------------------ ce qu'on affiche

   static String BuildActivity(long nNow) {
      String sDetails;
      String sState = null;
      long nStart = m_nSessionStart;
      int nMine = -1;
      int nOther = -1;
      int nRankElo = -1; // menus : badge du rang en grande image
      AIMatch cMatch = SoccerModule.m_cMatch;
      boolean bMatch = cMatch != null && !CoreLogic.m_bDemo && CoreLogic.m_cTeamDataLeft != null && CoreLogic.m_cTeamDataRight != null;
      if (bMatch) {
         if (cMatch != m_cLastMatch) {
            m_cLastMatch = cMatch;
            m_nMatchStart = nNow;
         }

         nStart = m_nMatchStart;
         boolean bOnline = ModNet.IsOnline();
         boolean bRight;
         if (bOnline) {
            bRight = ModNet.m_nRole == ModNet._ROLE_CLIENT && !ModNet.m_bSpectator; // l'invité joue à droite
         } else {
            // hors ligne, le joueur peut être l'invité (équipe de droite au coup d'envoi). Les index
            // d'équipe suivent les côtés du terrain : après la mi-temps (hors but en or) l'hôte est l'équipe 1
            // (même règle que ModElo.OnMatchEnd)
            int nHostTeam = cMatch.m_nHalfNo != 0 && !cMatch.m_bGoldGoal ? 1 : 0;
            Team cHost = cMatch.GetTeam(nHostTeam);
            Team cGuest = cMatch.GetTeam(1 - nHostTeam);
            bRight = cHost != null && cGuest != null && !cHost.m_bUserControled && cGuest.m_bUserControled;
         }
         TeamData cMine = bRight ? CoreLogic.m_cTeamDataRight : CoreLogic.m_cTeamDataLeft;
         TeamData cOther = bRight ? CoreLogic.m_cTeamDataLeft : CoreLogic.m_cTeamDataRight;
         nMine = cMine.m_nAnimalType;
         nOther = cOther.m_nAnimalType;
         int nFor = bRight ? cMatch.m_nScoreRight : cMatch.m_nScoreLeft;
         int nAgainst = bRight ? cMatch.m_nScoreLeft : cMatch.m_nScoreRight;
         if (bOnline) {
            if (ModNet.m_bSpectator || ModLobby.IsWatching()) {
               sDetails = T(_T_WATCH);
            } else if (ModLobby.IsRankedMatch()) {
               sDetails = T(_T_RANKED);
            } else {
               sDetails = T(_T_ONLINE);
            }

            String sPeer = ModLobby.m_sPeerName;
            if (sPeer != null && sPeer.length() > 0 && !ModNet.m_bSpectator) {
               sDetails = sDetails + " " + T(_T_VS) + StripTag(sPeer);
            }
         } else if (ModSurvival.IsActive()) {
            sDetails = T(_T_SURVIVAL) + ModSurvival.GetWave();
         } else if (CoreLogic.m_bLeague) {
            sDetails = T(_T_LEAGUE);
         } else if (CoreLogic.m_bChampionships) {
            sDetails = T(_T_CHAMP);
         } else if (CoreLogic.m_bMultiplayer) {
            sDetails = T(_T_LOCAL2);
         } else {
            sDetails = T(_T_AI);
         }

         sState = cMine.m_sName + "  " + nFor + " - " + nAgainst + "  " + cOther.m_sName;
      } else {
         m_cLastMatch = null;
         if (ModLobby.IsMenu()) {
            if (ModLobby.m_bQueued) {
               sDetails = T(_T_QUEUE);
            } else if (ModLobby.InRoom()) {
               sDetails = T(_T_ROOM);
            } else {
               sDetails = T(_T_ONLINE_MENU);
            }

            if (ModLobby.m_nMyElo > 0) {
               sState = T(_T_ONLINE_ELO) + ModLobby.m_nMyElo;
               nRankElo = ModLobby.m_nMyElo;
            }
         } else {
            sDetails = T(_T_MENU);
            if (CoreLogic.GetPlayer() != null) {
               int nElo = ModElo.GetElo();
               sState = T(_T_RANK) + ModElo.GetRankLabel(nElo) + " (" + nElo + ")";
               nRankElo = nElo;
            }
         }
      }

      StringBuffer b = new StringBuffer(512);
      b.append("{\"details\":").append(Json(sDetails));
      if (sState != null) {
         b.append(",\"state\":").append(Json(sState));
      }

      b.append(",\"timestamps\":{\"start\":").append(nStart / 1000L).append('}');
      if (nRankElo >= 0) {
         b.append(",\"assets\":{\"large_image\":").append(Json(RankKey(nRankElo)));
         b.append(",\"large_text\":").append(Json(ModElo.GetRankLabel(nRankElo) + " (" + nRankElo + " Elo)")).append('}');
      } else if (nMine >= 0 && nMine < _LOGO_KEYS.length) {
         b.append(",\"assets\":{\"large_image\":").append(Json(_LOGO_KEYS[nMine]));
         b.append(",\"large_text\":").append(Json(ETeams.GetTeamData(nMine).m_sName));
         if (nOther >= 0 && nOther < _LOGO_KEYS.length) {
            b.append(",\"small_image\":").append(Json(_LOGO_KEYS[nOther]));
            b.append(",\"small_text\":").append(Json(ETeams.GetTeamData(nOther).m_sName));
         }

         b.append('}');
      }

      b.append(",\"buttons\":[{\"label\":").append(Json(T(_T_BUTTON))).append(",\"url\":").append(Json(ModLinks._SITE)).append("}]");
      b.append('}');
      return b.toString();
   }

   // badge du rang dans les ressources Rich Presence : nom du fichier de web/public/img/ranks en minuscules
   // (rank_or_2, rank_challenger), images faites par mods/art/make_discord_ranks.py
   static final String[] _RANK_KEYS = new String[]{"bois", "bronze", "argent", "or", "platine", "diamant", "challenger"};

   static String RankKey(int nElo) {
      int nRank = Math.max(0, Math.min(_RANK_KEYS.length - 1, ModElo.GetRankIndex(nElo)));
      int nDiv = ModElo.GetDivision(nElo);
      return "rank_" + _RANK_KEYS[nRank] + (nDiv > 0 ? "_" + nDiv : "");
   }

   // « pseudo#tag » -> « pseudo »
   static String StripTag(String s) {
      int n = s.indexOf('#');
      return n > 0 ? s.substring(0, n) : s;
   }

   static String Json(String s) {
      if (s == null) {
         return "null";
      }

      if (s.length() > 120) {
         s = s.substring(0, 120); // Discord refuse plus de 128 caractères
      }

      StringBuffer b = new StringBuffer(s.length() + 8);
      b.append('"');
      for (int i = 0; i < s.length(); i++) {
         char c = s.charAt(i);
         if (c == '"' || c == '\\') {
            b.append('\\').append(c);
         } else if (c < ' ') {
            b.append(' ');
         } else {
            b.append(c);
         }
      }

      b.append('"');
      return b.toString();
   }

   // ------------------------------------------------------------------ fil Discord

   static void Start() {
      Thread cThread = new Thread() {
         public void run() {
            Loop();
         }
      };
      cThread.setDaemon(true);
      cThread.start();
   }

   static RandomAccessFile m_cPipe = null;
   static int m_nPid = 0;
   static int m_nSentGen = -1;
   static long m_nLastSend = 0L;
   static int m_nNonce = 0;
   static boolean m_bLoggedFail = false;

   static void Loop() {
      m_nPid = ReadPid();
      long nNextTry = 0L;
      while (true) {
         try {
            long nNow = System.currentTimeMillis();
            if (m_cPipe == null) {
               if (nNow >= nNextTry) {
                  nNextTry = nNow + _RETRY_GAP;
                  Connect();
               }
            } else if (m_sWanted != null && m_nWantedGen != m_nSentGen && nNow - m_nLastSend >= _SEND_GAP) {
               int nGen = m_nWantedGen;
               String sActivity = m_sWanted;
               m_nLastSend = nNow;
               StringBuffer b = new StringBuffer(sActivity.length() + 128);
               b.append("{\"cmd\":\"SET_ACTIVITY\",\"args\":{\"pid\":").append(m_nPid);
               b.append(",\"activity\":").append(sActivity).append("},\"nonce\":\"").append(++m_nNonce).append("\"}");
               Write(1, b.toString());
               String sReply = Read();
               if (sReply.indexOf("\"evt\":\"ERROR\"") >= 0) {
                  Log("[mod] Discord a refuse l'activite : " + sReply + "\n");
               }

               m_nSentGen = nGen;
            }

            Thread.sleep(250L);
         } catch (Throwable e) {
            if (m_cPipe != null) {
               Log("[mod] Discord : liaison coupee (" + e + ")\n");
            }

            Close();
            nNextTry = System.currentTimeMillis() + _RETRY_GAP;
            try {
               Thread.sleep(1000L);
            } catch (Throwable e2) {
            }
         }
      }
   }

   static void Connect() throws Exception {
      for (int i = 0; i < 10; i++) {
         try {
            m_cPipe = new RandomAccessFile("\\\\.\\pipe\\discord-ipc-" + i, "rw");
            break;
         } catch (Throwable e) {
            m_cPipe = null;
         }
      }

      if (m_cPipe == null) {
         if (!m_bLoggedFail) {
            m_bLoggedFail = true;
            Log("[mod] Discord n'est pas ouvert : pas de Rich Presence (nouvel essai toutes les 20 s)\n");
         }

         return;
      }

      Log("[mod] Discord : tube ouvert, poignee de main\n");
      Write(0, "{\"v\":1,\"client_id\":\"" + _CLIENT_ID + "\"}");
      String sReady = Read();
      if (sReady.indexOf("\"READY\"") < 0) {
         throw new Exception("poignee de main refusee : " + sReady);
      }

      m_bLoggedFail = false;
      m_nSentGen = -1;
      Log("[mod] Discord connecte (pid " + m_nPid + ")\n");
   }

   static void Close() {
      try {
         if (m_cPipe != null) {
            m_cPipe.close();
         }
      } catch (Throwable e) {
      }

      m_cPipe = null;
   }

   static void Write(int nOp, String sJson) throws Exception {
      byte[] tData = sJson.getBytes("UTF-8");
      byte[] tFrame = new byte[8 + tData.length];
      PutLE(tFrame, 0, nOp);
      PutLE(tFrame, 4, tData.length);
      System.arraycopy(tData, 0, tFrame, 8, tData.length);
      m_cPipe.write(tFrame);
   }

   static String Read() throws Exception {
      byte[] tHead = new byte[8];
      m_cPipe.readFully(tHead);
      int nOp = GetLE(tHead, 0);
      int nLen = GetLE(tHead, 4);
      if (nLen < 0 || nLen > 65536) {
         throw new Exception("trame invalide (" + nLen + ")");
      }

      byte[] tData = new byte[nLen];
      m_cPipe.readFully(tData);
      String s = new String(tData, "UTF-8");
      if (nOp == 2) {
         throw new Exception("fermee par Discord : " + s);
      }

      if (nOp == 3) { // PING : répondre PONG avec le même contenu
         Write(4, s);
         return Read();
      }

      return s;
   }

   static void PutLE(byte[] t, int n, int v) {
      t[n] = (byte)v;
      t[n + 1] = (byte)(v >> 8);
      t[n + 2] = (byte)(v >> 16);
      t[n + 3] = (byte)(v >> 24);
   }

   static int GetLE(byte[] t, int n) {
      return t[n] & 0xFF | (t[n + 1] & 0xFF) << 8 | (t[n + 2] & 0xFF) << 16 | (t[n + 3] & 0xFF) << 24;
   }

   // numéro du processus du jeu, écrit par le dinput.dll (winfix.c) ; 0 si absent
   static int ReadPid() {
      try {
         File f = new File("winfix.pid");
         if (!f.exists()) {
            Log("[mod] Discord : winfix.pid absent (dinput.dll trop ancien ?)\n");
            return 0;
         }

         FileInputStream in = new FileInputStream(f);
         byte[] t = new byte[32];
         int n = in.read(t);
         in.close();
         return Integer.parseInt(new String(t, 0, Math.max(0, n)).trim());
      } catch (Throwable e) {
         Log("[mod] Discord : winfix.pid illisible (" + e + ")\n");
         return 0;
      }
   }
}

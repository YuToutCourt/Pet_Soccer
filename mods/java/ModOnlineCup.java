import java.nio.ByteBuffer;

// [mod] Tournoi en ligne, côté jeu (notes/online-cup.md) : 16 joueurs, 4 poules de 4, puis quarts, demies et finale,
// gardé par le serveur (server/cups.py). Pas d'IA : chaque match oppose deux joueurs dans un salon classé que le
// serveur ouvre quand les deux ont cliqué « jouer » (comme un match entre amis de la ligue en ligne, ModOnlineLeague).
// L'équipe n'est pas attachée au joueur : il joue chaque match avec celle qu'il a choisie (« équipe ») à ce moment-là.
//
// Par le canal du salon (ModLobby) : tant que l'écran du tournoi est ouvert, le jeu redit « je regarde mon tournoi »
// (CP_SYNC) une fois par seconde, sa commande jusqu'à la réponse, ou « j'attends l'autre » (CP_PLAY) 3 fois par
// seconde. Chaque réponse redit tout le tournoi : joueurs, bilans de poule, matchs.
class ModOnlineCup {
   static final int _PKT_CUP = 31;
   static final int _PKT_CUP_INFO = 38;
   // commandes (CP_* de protocol.py)
   static final int _CP_SYNC = 0;
   static final int _CP_CREATE = 1;
   static final int _CP_JOIN = 2;
   static final int _CP_START = 3;
   static final int _CP_LEAVE = 4;
   static final int _CP_PLAY = 5;
   static final int _CP_SKIP = 6;
   static final int _CP_FORFEIT = 7;
   // issue d'une commande : celles de la ligue (ModOnlineLeague._LGE_*), plus :
   static final int _LGE_NOT_FULL = 12;
   // état d'un match (cup.py)
   static final int _PENDING = 0;
   static final int _PLAYED = 1;
   static final int _FORFEIT_A = 2;
   static final int _FORFEIT_B = 3;
   static final int _DOUBLE = 4;
   static final int _GROUP_ROUNDS = 3;
   static final int _MAX_MEMBERS = 16;
   // délai d'un tour proposé à la création, en minutes (0 : aucun)
   static final int[] _DELAYS = new int[]{10, 15, 20, 30, 45, 0};

   // --- réglages du prochain tournoi créé ---
   static int m_nDelayIndex = 2; // 20 min
   static int m_nHalfIndex = 1; // dans CoreLogic._HALF_TIMES : 4 min

   // --- écran ---
   static boolean m_bScreen = false; // l'écran du tournoi est ouvert : on le suit
   static boolean m_bPickTeam = false; // le choix de l'équipe a été ouvert depuis l'écran du tournoi
   static int m_nChanges = 0;

   // --- commande en cours, redite jusqu'à la réponse ---
   static int m_nCmd = -1;
   static String m_sCmdCode = "";
   static int m_nCmdMember = -1; // CP_FORFEIT
   static int m_nCmdFirstSeq = 0;
   static int m_nSeqFloor = 0;
   static long m_lNextSend = 0L;
   static int m_nLastCmd = -1;
   static int m_nLastError = 0;
   static long m_lLastErrorAt = 0L;

   // --- mon tournoi (dernière réponse du serveur) ---
   static boolean m_bHave = false;
   static String m_sCode = "";
   static int m_nFlags = 0;
   static int m_nVersion = 0;
   static int m_nDelay = 0;
   static int m_nHalf = 0;
   static int m_nSize = 16;
   static int m_nDeadline = -1;
   static long m_lDeadlineAt = 0L;
   static int m_nRound = -1; // tour en cours (0..2 : poules, puis le tableau), -1 avant le départ
   static int m_nRounds = 0;
   static int m_nGroups = 0;
   static int m_nMe = -1; // mon index parmi les joueurs
   static int m_nMyKey = -1; // mon match à jouer dans ce tour, -1 : aucun
   static int m_nChampion = -1;
   static int m_nMembers = 0;
   static String[] m_tName = new String[_MAX_MEMBERS];
   static int[] m_tMember = new int[_MAX_MEMBERS]; // drapeaux ModOnlineLeague._LGM_*
   static int[] m_tGroup = new int[_MAX_MEMBERS];
   static int[] m_tRank = new int[_MAX_MEMBERS]; // place dans la poule, à partir de 0
   static int[] m_tPlayed = new int[_MAX_MEMBERS];
   static int[] m_tGoalsFor = new int[_MAX_MEMBERS];
   static int[] m_tGoalsAgainst = new int[_MAX_MEMBERS];
   static int[] m_tPoints = new int[_MAX_MEMBERS];
   static int m_nMatches = 0;
   static int[] m_tA = new int[0];
   static int[] m_tB = new int[0];
   static int[] m_tGoalsA = new int[0];
   static int[] m_tGoalsB = new int[0];
   static int[] m_tState = new int[0];
   static int[] m_tMatchRound = new int[0];
   static int[] m_tMatchGroup = new int[0]; // -1 : tableau
   static int[] m_tWinner = new int[0]; // forfait des deux dans le tableau : qui passe
   static boolean m_bAnswered = false;

   // --- match : les deux cliquent « jouer », le serveur ouvre un salon classé entre eux ---
   static final long _WAIT_PLAY_MS = 300L;
   static final long _ROOM_START_MS = 20000L;
   static boolean m_bWaitFriend = false;
   static int m_nWaitKey = -1;
   static long m_lRoomSince = 0L;
   static boolean m_bFriendMatch = false; // le match en ligne en cours est celui du tournoi (retour à l'écran 27)
   static boolean m_bLastFriend = false; // l'écran montre l'issue de mon dernier match
   static int m_nMatchKey = -1;
   static boolean m_bMatchGolden = false;
   static String m_sFriendStop = "";
   static long m_lFriendStopAt = 0L;

   static void Log(String s) {
      GameObject.CrashLog("[mod] tournoi en ligne : " + s + "\n");
   }

   static String T(String sKey) {
      return Text.Get("&" + sKey + "&");
   }

   static boolean IsStarted() {
      return m_bHave && (m_nFlags & ModOnlineLeague._LGF_STARTED) != 0;
   }

   static boolean IsOwner() {
      return m_bHave && (m_nFlags & ModOnlineLeague._LGF_OWNER) != 0;
   }

   static boolean IsOver() {
      return m_bHave && (m_nFlags & ModOnlineLeague._LGF_OVER) != 0;
   }

   static boolean IsBusy() {
      return m_nCmd >= 0;
   }

   static boolean IsKnockout(int nKey) {
      return nKey >= 0 && nKey < m_nMatches && m_tMatchGroup[nKey] < 0;
   }

   static boolean IsGroupStage() {
      return m_nRound >= 0 && m_nRound < _GROUP_ROUNDS;
   }

   static int DeadlineLeft() {
      if (!m_bHave || m_nDeadline < 0) {
         return -1;
      }

      return Math.max(0, m_nDeadline - (int)((System.currentTimeMillis() - m_lDeadlineAt) / 1000L));
   }

   static void Clear() {
      m_bHave = false;
      m_sCode = "";
      m_nFlags = 0;
      m_nVersion = 0;
      m_nDeadline = -1;
      m_nRound = -1;
      m_nMe = -1;
      m_nMyKey = -1;
      m_nChampion = -1;
      m_nMembers = 0;
      m_nMatches = 0;
   }

   // ModLobby.Close : on quitte les écrans en ligne
   static void OnClose() {
      m_bScreen = false;
      m_bFriendMatch = false;
      m_bWaitFriend = false;
      m_bAnswered = false;
      m_nCmd = -1;
      Clear();
   }

   // Vainqueur d'un match tranché (index du joueur), -1 sinon
   static int Winner(int k) {
      if (k < 0 || k >= m_nMatches) {
         return -1;
      }

      switch (m_tState[k]) {
         case _PLAYED:
            return m_tGoalsA[k] > m_tGoalsB[k] ? m_tA[k] : (m_tGoalsA[k] < m_tGoalsB[k] ? m_tB[k] : -1);
         case _FORFEIT_A:
            return m_tB[k];
         case _FORFEIT_B:
            return m_tA[k];
         case _DOUBLE:
            return m_tWinner[k];
         default:
            return -1;
      }
   }

   // L'adversaire de mon match à jouer (index du joueur), -1 : aucun
   static int Opponent() {
      if (m_nMyKey < 0 || m_nMyKey >= m_nMatches) {
         return -1;
      }

      return m_tA[m_nMyKey] == m_nMe ? m_tB[m_nMyKey] : m_tA[m_nMyKey];
   }

   // Je suis encore dans le tableau (ou le tableau n'a pas commencé et je peux m'y qualifier)
   static boolean StillIn() {
      if (m_nMe < 0 || (m_tMember[m_nMe] & ModOnlineLeague._LGM_LEFT) != 0) {
         return false;
      }

      boolean bInKo = false;

      for (int k = 0; k < m_nMatches; k++) {
         if (m_tMatchGroup[k] < 0 && (m_tA[k] == m_nMe || m_tB[k] == m_nMe)) {
            bInKo = true;
            int w = Winner(k);
            if (w >= 0 && w != m_nMe) {
               return false;
            }
         }
      }

      return bInKo || IsGroupStage();
   }

   // ------------------------------------------------------------------ match

   static boolean CanPlay() {
      if (!IsStarted() || IsOver() || m_nMyKey < 0 || Opponent() < 0) {
         return false;
      }

      // ce match vient d'être joué : l'état qui le compte arrive (sauf match pas compté, à rejouer)
      int nResult = ModLobby.MatchResult();
      boolean bCounting = nResult == ModLobby._RESULT_RATED || nResult == ModLobby._RESULT_NONE && ModLobby.m_nRepMatch != 0;
      return !m_bLastFriend || m_nMatchKey != m_nMyKey || !bCounting;
   }

   static int GetHalfSeconds() {
      return ModNet.m_nDebugHalf > 0 ? ModNet.m_nDebugHalf : 60 * Math.max(1, m_nHalf);
   }

   // Match.Update : but en or à égalité dans le tableau (seul l'hôte décide, l'invité suit son état)
   static boolean IsGoldenGoal() {
      return m_bFriendMatch && m_bMatchGolden && !CoreLogic.m_bDemo;
   }

   // « jouer » : CP_PLAY redit jusqu'à ce que l'autre clique aussi ; le serveur ouvre alors le salon
   static void StartWaiting() {
      if (!CanPlay() || !ModLobby.IsOpen()) {
         return;
      }

      m_bWaitFriend = true;
      m_nWaitKey = m_nMyKey;
      m_lRoomSince = 0L;
      m_sFriendStop = "";
      m_bLastFriend = false;
      m_lNextSend = 0L;
      ModLobby.WantLeague();
      int nOther = Opponent();
      Log("match " + m_nWaitKey + " contre " + (nOther >= 0 ? m_tName[nOther] : "?") + " : attente");
   }

   static void StopWaiting(String sStop) {
      if (!m_bWaitFriend) {
         return;
      }

      m_bWaitFriend = false;
      m_sFriendStop = sStop;
      m_lFriendStopAt = System.currentTimeMillis();
      ModLobby.StopLeague();
      Log("match " + m_nWaitKey + " : attente arretee" + (sStop.length() > 0 ? " (" + sStop + ")" : ""));
   }

   // MenuOnlineCup.Tick : suit l'attente et le salon du match. Renvoie vrai si le match démarre.
   static boolean FriendFrame() {
      long lNow = System.currentTimeMillis();
      if (!m_bWaitFriend) {
         // retour d'un match : on quitte le salon une fois l'issue donnée par le serveur
         if (ModLobby.m_bCupRoom && !ModNet.IsOnline() && ModLobby.m_nRepMatch == 0) {
            Log("fin du match : on quitte le salon");
            ModLobby.StopLeague();
         }

         return false;
      }

      if (m_nMyKey != m_nWaitKey || !CanPlay()) {
         StopWaiting("LeagueOnWaitGone"); // le tour s'est fermé (délai, « passer »), ou l'autre a quitté
         return false;
      }

      if (!ModLobby.InRoom()) {
         if (ModLobby.m_nWant != ModLobby._WANT_LEAGUE) {
            m_lRoomSince = 0L;
            ModLobby.WantLeague();
         }

         return false;
      }

      if (!ModLobby.m_bCupRoom) {
         return false;
      }

      if (m_lRoomSince == 0L) {
         m_lRoomSince = lNow;
         Log("salon " + ModLobby.m_sRoom + " ouvert" + (ModLobby.IsHost() ? " (hote)" : ""));
      }

      if (!ModLobby.m_bPeerHere && lNow - m_lRoomSince > 3000L) {
         Log("l'adversaire n'est plus dans le salon");
         ModLobby.StopLeague();
         m_lRoomSince = 0L;
         return false;
      }

      // l'équipe choisie à ce moment-là (« équipe » de l'écran du tournoi)
      ModLobby.SetLeagueTeam(ModLobby.m_nMyAnimal, ModLobby.m_nMyClothes);
      if (ModLobby.GuestCheckStart()) {
         return true;
      }

      if (ModLobby.CanStart()) {
         ModLobby.HostStart();
         return true;
      }

      if (lNow - m_lRoomSince > _ROOM_START_MS) {
         StopWaiting("LeagueOnWaitFailed");
      }

      return false;
   }

   // ModLobby.BeginMatch, dans le salon du tournoi : le match part
   static void OnFriendMatchBegin(boolean bHost) {
      m_bWaitFriend = false;
      m_bFriendMatch = true;
      m_bLastFriend = true;
      m_nMatchKey = m_nWaitKey;
      m_bMatchGolden = IsKnockout(m_nWaitKey) || ModOnlineLeague.m_bDebugGolden;
      Log("match " + m_nWaitKey + (bHost ? " (hote)" : "") + (m_bMatchGolden ? ", but en or" : ""));
   }

   // MenuOnlineCup.Show : retour à l'écran du tournoi
   static void EndMatchMode() {
      m_bFriendMatch = false;
   }

   static String FriendResultText() {
      String s = ModLobby.ResultText();
      return s.length() > 0 ? s : T("LeagueOnResultWait");
   }

   // ------------------------------------------------------------------ commandes

   private static void Command(int nCmd) {
      m_nCmd = nCmd;
      m_nCmdFirstSeq = 0;
      m_nSeqFloor = ModLobby.m_nSeq + 1;
      m_lNextSend = 0L;
      m_nLastCmd = -1;
      m_nLastError = ModOnlineLeague._LGE_NONE;
   }

   static void Create() {
      Command(_CP_CREATE);
      Log("creation d'un tournoi, delai " + _DELAYS[m_nDelayIndex] + " min, mi-temps " + CoreLogic._HALF_TIMES[m_nHalfIndex] + " min");
   }

   static void Join(String sCode) {
      m_sCmdCode = sCode;
      Command(_CP_JOIN);
      Log("entree dans le tournoi " + sCode);
   }

   static void Start() {
      Command(_CP_START);
      Log("lancement");
   }

   static void Leave() {
      Command(_CP_LEAVE);
      Log("quitte le tournoi " + m_sCode);
   }

   static void Skip() {
      Command(_CP_SKIP);
      Log("tour passe");
   }

   static void Forfeit(int nMember) {
      m_nCmdMember = nMember;
      Command(_CP_FORFEIT);
      Log("forfait declare pour " + (nMember >= 0 && nMember < m_nMembers ? m_tName[nMember] : "?"));
   }

   // MenuChooseTeamColors.OnOK, choix ouvert depuis l'écran du tournoi : l'équipe de mes prochains matchs
   static void OnTeamChosen(int nAnimal, int nClothes) {
      m_bPickTeam = false;
      ModLobby.SetMyTeam(nAnimal, nClothes);
   }

   // ------------------------------------------------------------------ envoi (ModLobby.OnFrame)

   static void Frame(long lNow) throws java.io.IOException {
      if (!m_bScreen && m_nCmd < 0 || lNow < m_lNextSend) {
         return;
      }

      boolean bWait = m_nCmd < 0 && m_bWaitFriend && !ModLobby.InRoom();
      int nCmd = m_nCmd >= 0 ? m_nCmd : (bWait ? _CP_PLAY : _CP_SYNC);
      ByteBuffer b = ModLobby.Begin(_PKT_CUP);
      if (m_nCmd >= 0 && m_nCmdFirstSeq == 0) {
         m_nCmdFirstSeq = ModLobby.m_nSeq;
      }

      b.put((byte)nCmd);
      switch (nCmd) {
         case _CP_CREATE:
            b.putInt(_DELAYS[m_nDelayIndex]);
            b.put((byte)CoreLogic._HALF_TIMES[m_nHalfIndex]);
            break;
         case _CP_JOIN:
            ModNet.PutString(b, m_sCmdCode);
            break;
         case _CP_PLAY:
            b.putInt(m_nWaitKey);
            break;
         case _CP_FORFEIT:
            b.put((byte)m_nCmdMember);
      }

      ModLobby.Send(b);
      m_lNextSend = lNow + (m_nCmd >= 0 ? 300L : (bWait ? _WAIT_PLAY_MS : 1000L));
   }

   // ------------------------------------------------------------------ réception (ModLobby.OnPacket)

   static int Signed(int n) {
      return n == 255 ? -1 : n;
   }

   static void ReadInfo(ByteBuffer b) {
      int nSeq = b.getInt();
      int nError = b.get() & 0xFF;
      boolean bHere = b.get() != 0;
      if (nSeq < m_nSeqFloor) {
         return;
      }

      if (m_nCmd >= 0 && m_nCmdFirstSeq != 0 && nSeq >= m_nCmdFirstSeq) {
         if (nError != ModOnlineLeague._LGE_NONE) {
            Log("commande " + m_nCmd + " : erreur " + nError);
         }

         m_nLastCmd = m_nCmd;
         m_nLastError = nError;
         m_lLastErrorAt = System.currentTimeMillis();
         m_nCmd = -1;
         m_lNextSend = 0L;
      } else if (m_nCmd < 0 && m_bWaitFriend && nError != ModOnlineLeague._LGE_NONE) {
         Log("attente du match " + m_nWaitKey + " : erreur " + nError);
         m_nLastCmd = _CP_PLAY;
         m_nLastError = nError;
         m_lLastErrorAt = System.currentTimeMillis();
         StopWaiting("");
      }

      m_nChanges++;
      m_bAnswered = true;
      if (!bHere) {
         if (m_bHave) {
            Log("plus de tournoi");
         }

         Clear();
         return;
      }

      String sCode = ModNet.GetString(b);
      int nFlags = b.get() & 0xFF;
      int nVersion = b.getInt();
      int nDelay = b.getInt();
      int nHalf = b.get() & 0xFF;
      int nSize = b.get() & 0xFF;
      int nDeadline = b.getInt();
      int nRound = Signed(b.get() & 0xFF);
      int nRounds = b.get() & 0xFF;
      int nGroups = b.get() & 0xFF;
      int nMe = Signed(b.get() & 0xFF);
      int nMyKey = b.getShort();
      int nChampion = Signed(b.get() & 0xFF);
      int nMembers = Math.min(b.get() & 0xFF, _MAX_MEMBERS);
      String[] tName = new String[_MAX_MEMBERS];
      int[] tMember = new int[_MAX_MEMBERS];
      int[] tGroup = new int[_MAX_MEMBERS];
      int[] tRank = new int[_MAX_MEMBERS];
      int[] tPlayed = new int[_MAX_MEMBERS];
      int[] tFor = new int[_MAX_MEMBERS];
      int[] tAgainst = new int[_MAX_MEMBERS];
      int[] tPoints = new int[_MAX_MEMBERS];

      for (int i = 0; i < nMembers; i++) {
         tName[i] = ModNet.GetString(b);
         tMember[i] = b.get() & 0xFF;
         tGroup[i] = Signed(b.get() & 0xFF);
         tRank[i] = Signed(b.get() & 0xFF);
         tPlayed[i] = b.get() & 0xFF;
         b.get(); // gagnés
         b.get(); // nuls
         b.get(); // perdus
         tFor[i] = b.get() & 0xFF;
         tAgainst[i] = b.get() & 0xFF;
         tPoints[i] = b.get() & 0xFF;
      }

      int nMatches = b.get() & 0xFF;
      int[] tA = new int[nMatches];
      int[] tB = new int[nMatches];
      int[] tGA = new int[nMatches];
      int[] tGB = new int[nMatches];
      int[] tState = new int[nMatches];
      int[] tRound = new int[nMatches];
      int[] tGroupM = new int[nMatches];
      int[] tWinner = new int[nMatches];

      for (int k = 0; k < nMatches; k++) {
         tA[k] = Signed(b.get() & 0xFF);
         tB[k] = Signed(b.get() & 0xFF);
         tGA[k] = b.get() & 0xFF;
         tGB[k] = b.get() & 0xFF;
         tState[k] = b.get() & 0xFF;
         tRound[k] = b.get() & 0xFF;
         tGroupM[k] = Signed(b.get() & 0xFF);
         tWinner[k] = Signed(b.get() & 0xFF);
      }

      // tout est lu : un paquet tronqué (exception plus haut) ne laisse pas un tournoi à moitié changé
      if (!m_bHave || !sCode.equals(m_sCode)) {
         Log("tournoi " + sCode + ((nFlags & ModOnlineLeague._LGF_OWNER) != 0 ? " (createur)" : "") + ", " + nMembers + " / " + nSize + " joueurs");
      }

      if (nRound != m_nRound && nRound >= 0) {
         Log("tour " + (nRound + 1) + " / " + nRounds + (nMyKey >= 0 ? ", mon match " + nMyKey : ""));
      }

      m_bHave = true;
      m_sCode = sCode;
      m_nFlags = nFlags;
      m_nVersion = nVersion;
      m_nDelay = nDelay;
      m_nHalf = nHalf;
      m_nSize = nSize;
      m_nDeadline = nDeadline;
      m_lDeadlineAt = System.currentTimeMillis();
      m_nRound = nRound;
      m_nRounds = nRounds;
      m_nGroups = nGroups;
      m_nMe = nMe;
      m_nMyKey = nMyKey;
      m_nChampion = nChampion;
      m_nMembers = nMembers;
      m_tName = tName;
      m_tMember = tMember;
      m_tGroup = tGroup;
      m_tRank = tRank;
      m_tPlayed = tPlayed;
      m_tGoalsFor = tFor;
      m_tGoalsAgainst = tAgainst;
      m_tPoints = tPoints;
      m_nMatches = nMatches;
      m_tA = tA;
      m_tB = tB;
      m_tGoalsA = tGA;
      m_tGoalsB = tGB;
      m_tState = tState;
      m_tMatchRound = tRound;
      m_tMatchGroup = tGroupM;
      m_tWinner = tWinner;
   }

   // ------------------------------------------------------------------ textes

   static String ErrorText() {
      if (System.currentTimeMillis() - m_lLastErrorAt > 10000L) {
         return "";
      }

      switch (m_nLastError) {
         case ModOnlineLeague._LGE_UNKNOWN:
            return T(m_nLastCmd == _CP_JOIN && m_sCmdCode.length() == 0 ? "CupOnErrNoOpen" : "CupOnErrUnknown");
         case ModOnlineLeague._LGE_STARTED:
            return T("CupOnErrStarted");
         case ModOnlineLeague._LGE_FULL:
            return T("CupOnErrFull");
         case ModOnlineLeague._LGE_NOT_OWNER:
            return T("LeagueOnErrOwner");
         case ModOnlineLeague._LGE_NO_ACCOUNT:
            return T("LeagueOnErrAccount");
         case ModOnlineLeague._LGE_REFUSED:
            return T("LeagueOnErrRefused");
         case ModOnlineLeague._LGE_LIMIT:
            return T(m_nLastCmd == _CP_PLAY ? "LeagueOnErrRooms" : "CupOnErrLimit");
         case ModOnlineLeague._LGE_VERSION:
            return T("CupOnErrVersion");
         case ModOnlineLeague._LGE_REPLAY:
            return T("LeagueOnErrReplay");
         case ModOnlineLeague._LGE_BAD:
            return T("CupOnErrBad");
         case _LGE_NOT_FULL:
            return T("CupOnErrNotFull");
         default:
            return "";
      }
   }

   // Nom du tour : « Poules : tour 2 / 3 », « Quarts de finale », « Demi-finales », « Finale »
   static String RoundText(int nRound) {
      if (nRound < 0) {
         return "";
      }

      if (nRound < _GROUP_ROUNDS) {
         return T("CupOnGroupRound") + (nRound + 1) + " / " + _GROUP_ROUNDS;
      }

      int nLeft = m_nRounds - nRound; // 1 : finale, 2 : demies, 3 : quarts
      return T(nLeft <= 1 ? "CupOnFinal" : (nLeft == 2 ? "CupOnSemis" : "CupOnQuarters"));
   }

   static String GroupLetter(int nGroup) {
      return nGroup >= 0 && nGroup < 4 ? "ABCD".substring(nGroup, nGroup + 1) : "?";
   }
}

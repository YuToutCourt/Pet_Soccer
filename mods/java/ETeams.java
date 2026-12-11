public class ETeams {
   private static TeamData _TEAM_BEAR = null;
   private static TeamData _TEAM_BULL = null;
   private static TeamData _TEAM_CHICKEN = null;
   private static TeamData _TEAM_DINO = null;
   private static TeamData _TEAM_FROG = null;
   private static TeamData _TEAM_GIRAFFE = null;
   private static TeamData _TEAM_GORILLA = null;
   private static TeamData _TEAM_LION = null;
   private static TeamData _TEAM_PANTHER = null;
   private static TeamData _TEAM_SHARK = null;
   private static TeamData _TEAM_TURTLE = null;
   private static TeamData _TEAM_ROBO = null;
   // [mod] nouvelles equipes (voir notes/new-teams.md)
   private static TeamData _TEAM_PANDA = null;
   private static TeamData _TEAM_TIGER = null;
   // [mod] + Panda, Tigre (valeurs par defaut si team_stats.scr est absent)
   private static int[] m_nSkillsStrength = new int[]{90, 100, 80, 95, 85, 95, 90, 90, 90, 95, 90, 80, 100, 90};
   private static int[] m_nSkillsAccuracy = new int[]{90, 90, 90, 85, 85, 95, 90, 100, 100, 90, 100, 95, 85, 90};
   private static int[] m_nSkillsTurning = new int[]{90, 80, 100, 90, 100, 80, 90, 80, 80, 85, 80, 95, 85, 100};
   // [mod] valeurs du code (avant team_stats.scr) : une équipe que le serveur ne donne pas les reprend
   private static final int[] _DEF_STRENGTH = (int[])m_nSkillsStrength.clone();
   private static final int[] _DEF_ACCURACY = (int[])m_nSkillsAccuracy.clone();
   private static final int[] _DEF_TURNING = (int[])m_nSkillsTurning.clone();
   // [mod] en ligne : stats imposées par le serveur (ModLobby.ReadRules, server/team_rules.py) ; les nôtres attendent
   // ici le retour au menu principal (RestoreLocalStats)
   private static boolean m_bServerStats = false;
   private static int[][] m_tLocalSkills = null;
   private static float[] m_tLocalEffects = null;
   private static TeamData[] tTeams = null;
   // [mod] Stats lues dans data\team_stats.scr et appliquées en match (voir notes/team-stats.md)
   static final String _STATS_FILE = "data\\team_stats.scr";
   private static boolean m_bStatsLoaded = false;
   private static float m_fShotPowerPerPoint = 0.01F;
   private static float m_fShotDeviationPerPoint = 0.03F;
   private static float m_fSpeedPerPoint = 0.005F;
   // [mod] ForceEffects(a, c) : la Force change aussi la portée de tir (a) et, au-dessus de 90, remonte la limite
   // tir droit / lob (c) : plus de tirs droits en hauteur, moins de lobs (0 = désactivé)
   private static float m_fShotRangePerPoint = 0.0F;
   private static float m_fLobThresholdPerPoint = 0.0F;
   // [mod] KeeperMinReach(h) : hauteur minimale d'un gardien pour l'arrêt et le saut (0 = taille du modèle)
   private static float m_fKeeperMinReach = 0.0F;
   // [mod] KeeperMinWidth(w) : largeur minimale d'un gardien pour la portée de l'arrêt sur le côté (0 = taille du modèle)
   private static float m_fKeeperMinWidth = 0.0F;
   // [mod] FeintChance(p) : réussite en % d'une feinte contre un joueur de champ, pour tout le monde (Strategy.CalcFeint)
   static final float _DEF_FEINT_CHANCE = 60.0F;
   private static float m_fFeintChance = _DEF_FEINT_CHANCE;

   static void LoadStats() {
      if (m_bStatsLoaded) {
         return;
      }

      m_bStatsLoaded = true;
      ParseKeyword root = GameObject.ParseFile(_STATS_FILE);
      if (root == null) {
         GameObject.CrashLog("[mod] " + _STATS_FILE + " absent, stats d'origine\n");
         return;
      }

      for (ParseKeyword key = root; key != null; key = key.GetNext()) {
         if (key.Equals("Team")) {
            String sName = key.GetSParam(0);
            int nAnimal = -1;

            for (int i = 0; i < m_nSkillsStrength.length; i++) {
               if (EAnimals.m_sNames[i].equalsIgnoreCase(sName)) {
                  nAnimal = i;
               }
            }

            if (nAnimal == -1) {
               GameObject.CrashLog("[mod] team_stats : equipe inconnue " + sName + "\n");
            } else {
               m_nSkillsStrength[nAnimal] = key.GetIParam(1);
               m_nSkillsAccuracy[nAnimal] = key.GetIParam(2);
               m_nSkillsTurning[nAnimal] = key.GetIParam(3);
            }
         }

         if (key.Equals("Effects")) {
            m_fShotPowerPerPoint = key.GetFParam(0) / 100.0F;
            m_fShotDeviationPerPoint = key.GetFParam(1) / 100.0F;
            m_fSpeedPerPoint = key.GetFParam(2) / 100.0F;
         }

         if (key.Equals("ForceEffects")) {
            m_fShotRangePerPoint = key.GetFParam(0) / 100.0F;
            m_fLobThresholdPerPoint = key.GetFParam(1) / 100.0F;
         }

         if (key.Equals("KeeperMinReach")) {
            m_fKeeperMinReach = key.GetFParam(0);
         }

         if (key.Equals("KeeperMinWidth")) {
            m_fKeeperMinWidth = key.GetFParam(0);
         }

         if (key.Equals("FeintChance")) {
            m_fFeintChance = key.GetFParam(0);
         }
      }

      GameObject.CrashLog("[mod] stats chargees depuis " + _STATS_FILE + "\n");
   }

   // [mod] en ligne : les stats du serveur remplacent celles de data\\team_stats.scr. tNames, tSkills : équipes données
   // (Force, Précision, Réflexe) ; tEffects : Effects a b c, ForceEffects a c, KeeperMinReach, KeeperMinWidth (en %).
   // fFeintChance : FeintChance du serveur, < 0 s'il ne l'envoie pas (serveur d'avant la 2.9.2) : 60 par défaut.
   static void ApplyServerStats(String[] tNames, int[][] tSkills, float[] tEffects, float fFeintChance) {
      LoadStats();
      if (!m_bServerStats) {
         m_tLocalSkills = new int[][]{(int[])m_nSkillsStrength.clone(), (int[])m_nSkillsAccuracy.clone(), (int[])m_nSkillsTurning.clone()};
         m_tLocalEffects = new float[]{
            m_fShotPowerPerPoint, m_fShotDeviationPerPoint, m_fSpeedPerPoint, m_fShotRangePerPoint, m_fLobThresholdPerPoint,
            m_fKeeperMinReach, m_fKeeperMinWidth, m_fFeintChance
         };
      }

      m_bServerStats = true;
      System.arraycopy(_DEF_STRENGTH, 0, m_nSkillsStrength, 0, m_nSkillsStrength.length);
      System.arraycopy(_DEF_ACCURACY, 0, m_nSkillsAccuracy, 0, m_nSkillsAccuracy.length);
      System.arraycopy(_DEF_TURNING, 0, m_nSkillsTurning, 0, m_nSkillsTurning.length);

      for (int t = 0; t < tNames.length; t++) {
         for (int i = 0; i < m_nSkillsStrength.length; i++) {
            if (EAnimals.m_sNames[i].equalsIgnoreCase(tNames[t])) {
               m_nSkillsStrength[i] = tSkills[t][0];
               m_nSkillsAccuracy[i] = tSkills[t][1];
               m_nSkillsTurning[i] = tSkills[t][2];
            }
         }
      }

      m_fShotPowerPerPoint = tEffects[0] / 100.0F;
      m_fShotDeviationPerPoint = tEffects[1] / 100.0F;
      m_fSpeedPerPoint = tEffects[2] / 100.0F;
      m_fShotRangePerPoint = tEffects[3] / 100.0F;
      m_fLobThresholdPerPoint = tEffects[4] / 100.0F;
      m_fKeeperMinReach = tEffects[5];
      m_fKeeperMinWidth = tEffects[6];
      m_fFeintChance = fFeintChance >= 0.0F ? Math.min(fFeintChance, 100.0F) : _DEF_FEINT_CHANCE;
   }

   // [mod] retour hors ligne (ModLobby.Close) : nos stats reviennent
   static void RestoreLocalStats() {
      if (!m_bServerStats) {
         return;
      }

      m_bServerStats = false;
      System.arraycopy(m_tLocalSkills[0], 0, m_nSkillsStrength, 0, m_nSkillsStrength.length);
      System.arraycopy(m_tLocalSkills[1], 0, m_nSkillsAccuracy, 0, m_nSkillsAccuracy.length);
      System.arraycopy(m_tLocalSkills[2], 0, m_nSkillsTurning, 0, m_nSkillsTurning.length);
      m_fShotPowerPerPoint = m_tLocalEffects[0];
      m_fShotDeviationPerPoint = m_tLocalEffects[1];
      m_fSpeedPerPoint = m_tLocalEffects[2];
      m_fShotRangePerPoint = m_tLocalEffects[3];
      m_fLobThresholdPerPoint = m_tLocalEffects[4];
      m_fKeeperMinReach = m_tLocalEffects[5];
      m_fKeeperMinWidth = m_tLocalEffects[6];
      m_fFeintChance = m_tLocalEffects[7];
      GameObject.CrashLog("[mod] stats d'equipe locales remises\n");
   }

   // réussite en % d'une feinte contre un joueur de champ (Strategy.CalcFeint)
   static float GetFeintChance() {
      LoadStats();
      return m_fFeintChance;
   }

   private static boolean IsTeamAnimal(int nAnimal) {
      return nAnimal >= 0 && nAnimal < m_nSkillsStrength.length;
   }

   // Force : multiplicateur de puissance des tirs (90 = jeu d'origine)
   static float GetShotPowerMul(int nAnimal) {
      LoadStats();
      return !IsTeamAnimal(nAnimal) ? 1.0F : Math.max(0.1F, 1.0F + (m_nSkillsStrength[nAnimal] - 90) * m_fShotPowerPerPoint);
   }

   // Précision : multiplicateur de dispersion des tirs (plus petit = plus précis)
   static float GetShotDeviationMul(int nAnimal) {
      LoadStats();
      return !IsTeamAnimal(nAnimal) ? 1.0F : Math.max(0.1F, 1.0F + (90 - m_nSkillsAccuracy[nAnimal]) * m_fShotDeviationPerPoint);
   }

   // Réflexe : multiplicateur de vitesse de déplacement
   static float GetSpeedMul(int nAnimal) {
      LoadStats();
      return !IsTeamAnimal(nAnimal) ? 1.0F : Math.max(0.1F, 1.0F + (m_nSkillsTurning[nAnimal] - 90) * m_fSpeedPerPoint);
   }

   // [mod] écran de choix d'équipe : stat 0 = Force, 1 = Précision, 2 = Vitesse (Réflexe), sur les équipes jouables
   static final int _STAT_STRENGTH = 0;
   static final int _STAT_ACCURACY = 1;
   static final int _STAT_SPEED = 2;

   private static int[] StatArray(int nStat) {
      return nStat == _STAT_STRENGTH ? m_nSkillsStrength : (nStat == _STAT_ACCURACY ? m_nSkillsAccuracy : m_nSkillsTurning);
   }

   static float GetStatValue(int nStat, int nAnimal) {
      LoadStats();
      return !IsTeamAnimal(nAnimal) ? 90.0F : StatArray(nStat)[nAnimal];
   }

   static float GetStatAverage(int nStat) {
      LoadStats();
      int[] t = StatArray(nStat);
      float fSum = 0.0F;

      for (int i = 0; i < t.length; i++) {
         fSum += t[i];
      }

      return fSum / t.length;
   }

   // plus grand écart à la moyenne (au moins 1) : l'équipe la plus éloignée remplit la demi-barre
   static float GetStatMaxSpread(int nStat) {
      float fAvg = GetStatAverage(nStat);
      int[] t = StatArray(nStat);
      float fMax = 1.0F;

      for (int i = 0; i < t.length; i++) {
         fMax = Math.max(fMax, Math.abs(t[i] - fAvg));
      }

      return fMax;
   }

   // multiplicateur en match pour une valeur de stat (mêmes formules que GetShotPowerMul, GetShotDeviationMul, GetSpeedMul)
   static float StatMul(int nStat, float fValue) {
      LoadStats();
      if (nStat == _STAT_STRENGTH) {
         return Math.max(0.1F, 1.0F + (fValue - 90.0F) * m_fShotPowerPerPoint);
      } else {
         return nStat == _STAT_ACCURACY
            ? Math.max(0.1F, 1.0F + (90.0F - fValue) * m_fShotDeviationPerPoint)
            : Math.max(0.1F, 1.0F + (fValue - 90.0F) * m_fSpeedPerPoint);
      }
   }

   // effet en match comparé à la moyenne des équipes, en % arrondi (positif = mieux que la moyenne)
   static int GetStatEffectPct(int nStat, int nAnimal) {
      float fTeam = StatMul(nStat, GetStatValue(nStat, nAnimal));
      float fAvg = StatMul(nStat, GetStatAverage(nStat));
      float fPct = nStat == _STAT_ACCURACY ? (1.0F - fTeam / fAvg) * 100.0F : (fTeam / fAvg - 1.0F) * 100.0F;
      return Math.round(fPct);
   }

   // [mod] Force : multiplicateur de la portée de tir (Strategy.ShotRadius) ; seulement un bonus au-dessus de 90 :
   // sous 90 la portée reste celle du jeu d'origine (la pénalité faisait s'effondrer Robot et Panthère, série 2)
   static float GetShotRangeMul(int nAnimal) {
      LoadStats();
      return !IsTeamAnimal(nAnimal) ? 1.0F : 1.0F + Math.max(0, m_nSkillsStrength[nAnimal] - 90) * m_fShotRangePerPoint;
   }

   // [mod] Force : multiplicateur de la hauteur au-dessus de laquelle un tir part en lob (70 dans le jeu d'origine,
   // AIFootBaller.Shot) ; seulement au-dessus de 90 : un petit frappeur ne lobe pas plus qu'avant
   static float GetLobThresholdMul(int nAnimal) {
      LoadStats();
      return !IsTeamAnimal(nAnimal) ? 1.0F : 1.0F + Math.max(0, m_nSkillsStrength[nAnimal] - 90) * m_fLobThresholdPerPoint;
   }

   // [mod] hauteur d'un gardien pour l'arrêt et le saut : au moins KeeperMinReach (aide les petits gardiens)
   static float GetKeeperReach(FootBaller cGK) {
      LoadStats();
      return Math.max(cGK.fHeight, m_fKeeperMinReach);
   }

   // [mod] distance à laquelle un gardien arrête le ballon (AIFootBaller, BumpDefenceBall) : comme si le modèle
   // faisait au moins KeeperMinWidth de large ; la hitbox, le tacle et la réception ne changent pas
   static float GetKeeperCatchDistance(FootBaller cGK) {
      LoadStats();
      float fWidth = cGK.vMeshExtents == null ? 0.0F : cGK.vMeshExtents.fX;
      return cGK.fCanAttachBallDistance + Math.max(0.0F, m_fKeeperMinWidth - fWidth) / 2.0F;
   }

   static int GetHomeField(int nAnimal) {
      switch (nAnimal) {
         case 0:
            return 0;
         case 1:
            return 1;
         case 2:
            return 2;
         case 3:
            return 3;
         case 4:
            return 4;
         case 5:
            return 5;
         case 6:
            return 6;
         case 7:
            return 7;
         case 8:
            return 8;
         case 9:
            return 9;
         case 10:
            return 10;
         case 11:
            return 11;
         // [mod] pas de stade propre : Panda chez les gorilles (jungle), Tigre chez les pantheres
         case 12:
            return 6;
         case 13:
            return 8;
         default:
            return -1;
      }
   }

   static void InitTeamData() {
      _TEAM_BEAR = new TeamData(
         Text.Get("&TeamBears&"),
         Text.Get("&TeamBearsAbr&"),
         Text.Get("&TeamBearsMin&"),
         Text.Get("&TeamBearsInfo&"),
         Text.Get("&TeamBearsPlayers&"),
         ETeamLogos._LOGO_BEAR,
         0
      );
      _TEAM_BULL = new TeamData(
         Text.Get("&TeamBulls&"),
         Text.Get("&TeamBullsAbr&"),
         Text.Get("&TeamBullsMin&"),
         Text.Get("&TeamBullsInfo&"),
         Text.Get("&TeamBullsPlayers&"),
         ETeamLogos._LOGO_BULL,
         1
      );
      _TEAM_CHICKEN = new TeamData(
         Text.Get("&TeamChickens&"),
         Text.Get("&TeamChickensAbr&"),
         Text.Get("&TeamChickensMin&"),
         Text.Get("&TeamChickensInfo&"),
         Text.Get("&TeamChickensPlayers&"),
         ETeamLogos._LOGO_CHICKEN,
         2
      );
      _TEAM_DINO = new TeamData(
         Text.Get("&TeamDinos&"),
         Text.Get("&TeamDinosAbr&"),
         Text.Get("&TeamDinosMin&"),
         Text.Get("&TeamDinosInfo&"),
         Text.Get("&TeamDinosPlayers&"),
         ETeamLogos._LOGO_DINO,
         3
      );
      _TEAM_FROG = new TeamData(
         Text.Get("&TeamFrogs&"),
         Text.Get("&TeamFrogsAbr&"),
         Text.Get("&TeamFrogsMin&"),
         Text.Get("&TeamFrogsInfo&"),
         Text.Get("&TeamFrogsPlayers&"),
         ETeamLogos._LOGO_FROG,
         4
      );
      _TEAM_GIRAFFE = new TeamData(
         Text.Get("&TeamGiraffes&"),
         Text.Get("&TeamGiraffesAbr&"),
         Text.Get("&TeamGiraffesMin&"),
         Text.Get("&TeamGiraffesInfo&"),
         Text.Get("&TeamGiraffesPlayers&"),
         ETeamLogos._LOGO_GIRAFFE,
         5
      );
      _TEAM_GORILLA = new TeamData(
         Text.Get("&TeamGorillas&"),
         Text.Get("&TeamGorillasAbr&"),
         Text.Get("&TeamGorillasMin&"),
         Text.Get("&TeamGorillasInfo&"),
         Text.Get("&TeamGorillasPlayers&"),
         ETeamLogos._LOGO_GORILLA,
         6
      );
      _TEAM_LION = new TeamData(
         Text.Get("&TeamLions&"),
         Text.Get("&TeamLionsAbr&"),
         Text.Get("&TeamLionsMin&"),
         Text.Get("&TeamLionsInfo&"),
         Text.Get("&TeamLionsPlayers&"),
         ETeamLogos._LOGO_LION,
         7
      );
      _TEAM_PANTHER = new TeamData(
         Text.Get("&TeamPanthers&"),
         Text.Get("&TeamPanthersAbr&"),
         Text.Get("&TeamPanthersMin&"),
         Text.Get("&TeamPanthersInfo&"),
         Text.Get("&TeamPanthersPlayers&"),
         ETeamLogos._LOGO_PANTHER,
         8
      );
      _TEAM_SHARK = new TeamData(
         Text.Get("&TeamSharks&"),
         Text.Get("&TeamSharksAbr&"),
         Text.Get("&TeamSharksMin&"),
         Text.Get("&TeamSharksInfo&"),
         Text.Get("&TeamSharksPlayers&"),
         ETeamLogos._LOGO_SHARK,
         9
      );
      _TEAM_TURTLE = new TeamData(
         Text.Get("&TeamTurtles&"),
         Text.Get("&TeamTurtlesAbr&"),
         Text.Get("&TeamTurtlesMin&"),
         Text.Get("&TeamTurtlesInfo&"),
         Text.Get("&TeamTurtlesPlayers&"),
         ETeamLogos._LOGO_TURTLE,
         10
      );
      _TEAM_ROBO = new TeamData(
         Text.Get("&TeamRobos&"),
         Text.Get("&TeamRobosAbr&"),
         Text.Get("&TeamRobosMin&"),
         Text.Get("&TeamRobosInfo&"),
         Text.Get("&TeamRobosPlayers&"),
         ETeamLogos._LOGO_ROBO,
         11
      );
      _TEAM_PANDA = new TeamData(
         Text.Get("&TeamPandas&"),
         Text.Get("&TeamPandasAbr&"),
         Text.Get("&TeamPandasMin&"),
         Text.Get("&TeamPandasInfo&"),
         Text.Get("&TeamPandasPlayers&"),
         ETeamLogos._LOGO_PANDA,
         12
      );
      _TEAM_TIGER = new TeamData(
         Text.Get("&TeamTigers&"),
         Text.Get("&TeamTigersAbr&"),
         Text.Get("&TeamTigersMin&"),
         Text.Get("&TeamTigersInfo&"),
         Text.Get("&TeamTigersPlayers&"),
         ETeamLogos._LOGO_TIGER,
         13
      );
      tTeams = new TeamData[]{
         _TEAM_BEAR,
         _TEAM_BULL,
         _TEAM_CHICKEN,
         _TEAM_DINO,
         _TEAM_FROG,
         _TEAM_GIRAFFE,
         _TEAM_GORILLA,
         _TEAM_LION,
         _TEAM_PANTHER,
         _TEAM_SHARK,
         _TEAM_TURTLE,
         _TEAM_ROBO,
         _TEAM_PANDA,
         _TEAM_TIGER
      };
   }

   static TeamData GetTeamData(int nAnimal) {
      if (tTeams == null) {
         InitTeamData();
      }

      if (nAnimal >= tTeams.length || nAnimal < 0) {
         Tools.CrashLogWarning("ETeams proba pobrania zespolu spoza zakresu " + nAnimal);
         nAnimal %= tTeams.length;
      }

      return tTeams[nAnimal];
   }

   static TeamData[] GetTeamDataTab() {
      if (tTeams == null) {
         InitTeamData();
      }

      return tTeams;
   }

   static int GetSkillStrength(int nAnimal) {
      LoadStats();
      return m_nSkillsStrength[nAnimal];
   }

   static int GetSkillTurning(int nAnimal) {
      LoadStats();
      return m_nSkillsTurning[nAnimal];
   }

   static int GetSkillAccuracy(int nAnimal) {
      LoadStats();
      return m_nSkillsAccuracy[nAnimal];
   }
}

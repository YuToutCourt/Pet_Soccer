import java.net.DatagramPacket;
import java.net.DatagramSocket;
import java.net.InetSocketAddress;
import java.nio.ByteBuffer;

// [mod] Elo contre l'IA (solo) du profil, envoyé au serveur pour le site, qui l'affiche en petit à côté du rang en
// ligne (notes/elo.md, paquet PKT_SOLO de server/protocol.py). Seulement si le profil a déjà un compte en ligne
// (online.dat) : on n'en crée pas ici. Envoyé au menu principal (lancement, retour, changement de profil) et après
// chaque match classé, quand il a changé. Le serveur le croit et ne répond pas ; sans réseau, rien ne se passe.
class ModSoloRank {
   static final int _PKT_SOLO = 30;
   static final int _VERSION = 1; // SOLO_VERSION de protocol.py
   static final int _MIN_SIZE = 96; // le serveur ignore les paquets plus courts (protocol.SOLO_MIN_SIZE)
   private static final long[] _DELAYS = new long[]{0L, 2000L, 5000L}; // UDP : trois envois, au cas où un se perd
   private static String m_sLastSent = null; // dernier bilan envoyé (jeton + champs) : rien de neuf, rien à envoyer

   static void Sync() {
      try {
         if (CoreLogic.GetPlayer() == null) {
            return;
         }

         String sToken = ModLobby.ReadToken(ModLobby.ProfileName().replace(';', ','));
         if (sToken.length() < 16) {
            return; // ce profil n'est jamais allé en ligne
         }

         int[] tRecord = ModElo.GetSoloRecord();
         StringBuffer sKey = new StringBuffer(sToken);

         for (int i = 0; i < ModElo._FIELDS; i++) {
            sKey.append(';').append(tRecord[i]);
         }

         if (sKey.toString().equals(m_sLastSent)) {
            return;
         }

         m_sLastSent = sKey.toString();
         ModLobby.LoadConfig(); // adresse du serveur (data\online.scr) : lue ici, le moteur ne se lit pas hors de son fil
         final String sHost = ModLobby.m_sServerHost;
         final int nPort = ModLobby.m_nServerPort;
         final byte[] tPacket = Build(sToken, tRecord);
         GameObject.CrashLog("[mod] Elo solo " + tRecord[ModElo._ELO] + " (" + tRecord[ModElo._GAMES] + " matchs) envoye a "
            + sHost + ":" + nPort + "\n");
         // la recherche de l'adresse du serveur peut prendre plusieurs secondes : jamais dans le fil du jeu
         Thread cThread = new Thread() {
            public void run() {
               Send(sHost, nPort, tPacket);
            }
         };
         cThread.setDaemon(true);
         cThread.start();
      } catch (Throwable e) {
         GameObject.CrashLog("[mod] Elo solo non envoye : " + e + "\n");
      }
   }

   static byte[] Build(String sToken, int[] tRecord) {
      ByteBuffer b = ByteBuffer.allocate(256);
      b.putInt(ModNet._MAGIC);
      b.put((byte)_PKT_SOLO);
      b.putInt(0); // pas d'identifiant de jeu ni de numéro : hors de tout salon
      b.putInt(0);
      b.putShort((short)_VERSION);
      ModNet.PutString(b, sToken);

      for (int i = 0; i < ModElo._FIELDS; i++) {
         b.putInt(tRecord[i]); // Elo, matchs, victoires, nuls, défaites, record
      }

      while (b.position() < _MIN_SIZE) {
         b.put((byte)0);
      }

      byte[] t = new byte[b.position()];
      b.flip();
      b.get(t);
      return t;
   }

   // Dans un fil à part : pas de journal (CrashLog appartient au fil du jeu), une erreur est simplement ignorée.
   static void Send(String sHost, int nPort, byte[] tPacket) {
      DatagramSocket cSocket = null;

      try {
         InetSocketAddress cAddr = new InetSocketAddress(sHost, nPort);
         if (cAddr.isUnresolved()) {
            return;
         }

         cSocket = new DatagramSocket();

         for (int i = 0; i < _DELAYS.length; i++) {
            Thread.sleep(i == 0 ? _DELAYS[0] : _DELAYS[i] - _DELAYS[i - 1]);
            cSocket.send(new DatagramPacket(tPacket, tPacket.length, cAddr));
         }
      } catch (Throwable e) {
      } finally {
         if (cSocket != null) {
            cSocket.close();
         }
      }
   }
}

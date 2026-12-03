public class ActionBackInside extends Action {
   public void Inner() {
      // [mod] le jeu d'origine prenait forward x (versCentre x forward) : la part de « vers le centre »
      // perpendiculaire au regard, fixée une seule fois. Un joueur qui regardait vers l'extérieur partait sur le côté
      // ou continuait dehors (todo.md, frog vs shark). On court droit vers le point du terrain le plus proche.
      super.m_cAIFootBaller.ChangeActivity("Bieganie");
      super.m_cAIFootBaller
         .ChangeDirectionLogic(
            super.m_cAIFootBaller.m_cStrategy.GetActionDirToDest(super.m_cAIFootBaller, ModBounds.InsidePoint(super.m_cAIFootBaller), false)
         );
      super.Inner();
   }
}

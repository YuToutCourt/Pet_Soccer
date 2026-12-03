// Pseudo d'un compte en ligne avec son tag (« yu#a3f9 ») : deux comptes du même pseudo n'ont jamais le même tag.
// Sans compte (salon privé d'un vieux jeu), le pseudo seul.
export function Tagged({ name, tag }: { name: string; tag: string | null | undefined }) {
  return (
    <>
      {name}
      {tag && <span className="font-normal text-ink-muted">#{tag}</span>}
    </>
  );
}

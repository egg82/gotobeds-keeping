// A name typed in the ledger and not yet signed: kept in this browser's storage only, per save, so a reload finds it
// still written there. It never goes to the server and is never logged; signing clears it. Storage that is missing or
// refuses gives an empty field.

/** The ledger's unsigned name for one save. */
export interface Draft {
  read(): string;
  write(name: string): void;
}

export function ledgerDraft(saveId: number, storage: () => Storage = () => localStorage): Draft {
  const key = `gotobeds.ledger.${saveId}`;
  return {
    read: () => {
      try {
        return storage().getItem(key) ?? '';
      } catch {
        return '';
      }
    },
    write: (name) => {
      try {
        if (name === '') storage().removeItem(key);
        else storage().setItem(key, name);
      } catch {
        // storage blocked: the name lives only in the field
      }
    },
  };
}

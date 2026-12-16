import type { HTMLAttributes, ReactNode } from 'react';

/**
 * Direction island: wrap names, ids, codes, emails and URLs so they keep their own
 * direction inside Arabic text. Renders <bdi>, which isolates the text.
 */
export function Bdi({ children, ...rest }: { children: ReactNode } & HTMLAttributes<HTMLElement>) {
  return <bdi {...rest}>{children}</bdi>;
}

export default Bdi;

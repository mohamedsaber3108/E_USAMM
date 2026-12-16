import { cloneElement, isValidElement, type ReactElement } from 'react';
import { useTranslation } from 'react-i18next';

/**
 * Flips a direction icon (arrows, chevrons) in RTL. Wrap one icon element:
 *   <DirIcon><ChevronRight className="h-4 w-4" /></DirIcon>
 * In RTL it adds the class `-scale-x-100` (plain class, not a Tailwind rtl: variant) and sets
 * aria-hidden. The flip follows the i18n language, so it also works where the html dir is set late.
 */
export function DirIcon({ children, flip = true }: { children: ReactElement<{ className?: string }>; flip?: boolean }) {
  const { i18n } = useTranslation();
  if (!isValidElement(children)) return null;
  const rtl = i18n.dir(i18n.language) === 'rtl';
  const base = children.props.className ?? '';
  const className = flip && rtl ? `${base} -scale-x-100`.trim() : base;
  return cloneElement(children, { className, 'aria-hidden': true } as Record<string, unknown>);
}

export default DirIcon;

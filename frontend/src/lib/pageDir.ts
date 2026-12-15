/** Text direction for an admin page root, from the active language code. Arabic is right to left. */
export const pageDir = (lng: string): 'rtl' | 'ltr' => (lng.startsWith('ar') ? 'rtl' : 'ltr');

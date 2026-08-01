import TourSpotlight from './TourSpotlight';
import TourTooltip from './TourTooltip';
import { useTour } from '@/contexts/TourContext';

export default function Tour() {
  const { isActive } = useTour();

  if (!isActive) return null;

  return (
    <>
      <TourSpotlight />
      <TourTooltip />
    </>
  );
}

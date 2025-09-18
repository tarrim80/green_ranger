import { useTheme } from 'vuetify';
import { SURVEY_STATUSES } from '@/constants/survey_statuses';
import { TREE_CONDITIONS } from '@/constants/tree_conditions';

export function useStatusDisplay() {
  const theme = useTheme();
  const colors = theme.global.current.value.colors;

  const getSurveyStatusProps = (status) => {
    switch (status) {
      case SURVEY_STATUSES.APPROVED:
        return { color: colors.success }; // Green
      case SURVEY_STATUSES.REJECTED:
        return { color: colors.error };   // Red
      case SURVEY_STATUSES.ON_REVIEW:
        return { color: colors.warning }; // Orange
      case SURVEY_STATUSES.NEEDS_CORRECTION:
        return { color: colors.info };    // Blue
      default:
        return { color: colors.grey };
    }
  };

  const getTreeConditionColor = (condition) => {
    if (!condition) {
        return '#009688'; // Default color
    }
    switch (condition) {
        case TREE_CONDITIONS.HEALTHY:
            return '#4CAF50';
        case TREE_CONDITIONS.WEAKENED:
            return '#AFB42B';
        case TREE_CONDITIONS.OPPRESSED:
            return '#FFEB3B';
        case TREE_CONDITIONS.DRYING:
            return '#FB8C00';
        case TREE_CONDITIONS.DEAD:
            return '#A1887F';
        case TREE_CONDITIONS.REMOVED:
            return '#9E9E9E';
        default:
            return '#009688';
    }
  };

  return {
    getSurveyStatusProps,
    getTreeConditionColor,
  };
}
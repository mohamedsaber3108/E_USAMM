import { courseInfo } from "@/data/courseContent";
import { Target, Users, Clock, Award, CheckCircle } from "lucide-react";

export const CourseOverview = () => {
  return (
    <div className="bg-card rounded-2xl shadow-lg p-6 mb-8 animate-fade-in">
      <div className="grid md:grid-cols-2 gap-6">
        {/* Left Column - Course Info */}
        <div>
          <div className="flex items-center gap-2 text-sm text-muted-foreground mb-2">
            <span className="px-3 py-1 bg-primary/10 text-primary rounded-full font-medium">
              {courseInfo.category}
            </span>
            <span>•</span>
            <span>{courseInfo.subcategory}</span>
          </div>
          <h2 className="text-h3 font-heading font-bold text-foreground mb-3">
            {courseInfo.title}
          </h2>
          <p className="text-muted-foreground leading-relaxed mb-4">
            {courseInfo.description}
          </p>
          <div className="flex flex-wrap gap-4 text-sm">
            <div className="flex items-center gap-2">
              <Award className="w-4 h-4 text-primary" />
              <span>{courseInfo.level}</span>
            </div>
            <div className="flex items-center gap-2">
              <Clock className="w-4 h-4 text-primary" />
              <span>{courseInfo.duration}</span>
            </div>
            <div className="flex items-center gap-2">
              <Users className="w-4 h-4 text-primary" />
              <span>Age: {courseInfo.ageGroup}</span>
            </div>
          </div>
        </div>

        {/* Right Column - Learning Outcomes */}
        <div className="bg-muted/50 rounded-xl p-5">
          <div className="flex items-center gap-2 mb-4">
            <Target className="w-5 h-5 text-primary" />
            <h3 className="font-heading font-semibold">Learning Outcomes</h3>
          </div>
          <ul className="space-y-2">
            {courseInfo.learningOutcomes.map((outcome, index) => (
              <li key={index} className="flex items-start gap-2 text-sm">
                <CheckCircle className="w-4 h-4 text-success mt-0.5 flex-shrink-0" />
                <span className="text-muted-foreground">{outcome}</span>
              </li>
            ))}
          </ul>
        </div>
      </div>
    </div>
  );
};

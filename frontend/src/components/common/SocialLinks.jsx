
import { Camera, Play, Users } from "lucide-react";
import { siteConfig } from "../../config/siteConfig";
import "./SocialLinks.css";

const socialIcons = {
  instagram: Camera,
  youtube: Play,
  facebook: Users,
};

export default function SocialLinks({ className = "" }) {
  return (
    <div className={`social-links ${className}`}>
      {Object.entries(siteConfig.social).map(([key, social]) => {
        const Icon = socialIcons[key];

        if (!Icon || !social.url) return null;

        return (
          <a
            key={key}
            href={social.url}
            target="_blank"
            rel="noopener noreferrer"
            aria-label={`Visit ${social.name}`}
            title={social.name}
          >
            <Icon size={18} strokeWidth={1.8} />
          </a>
        );
      })}
    </div>
  );
}

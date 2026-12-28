
import { Camera, Facebook, Play } from "lucide-react";
import { siteConfig } from "../../config/siteConfig";
import "./SocialLinks.css";

const socialIcons = {
  instagram: Camera,
  youtube: Play,
  facebook: Facebook,
};

export default function SocialLinks({ className = "" }) {
  return (
    <div className={`social-links ${className}`}>
      {Object.entries(siteConfig.social).map(([key, social]) => {
        const Icon = socialIcons[key];

        return (
          <a
            key={key}
            href={social.url}
            target="_blank"
            rel="noopener noreferrer"
            aria-label={`Visit NEXORA on ${social.name}`}
            title={social.name}
          >
            <Icon size={18} strokeWidth={1.8} />
          </a>
        );
      })}
    </div>
  );
}

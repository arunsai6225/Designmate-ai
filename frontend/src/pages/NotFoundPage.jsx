import { Link } from "react-router-dom";

export default function NotFoundPage() {
  return <section className="not-found"><span className="section-kicker">PAGE NOT FOUND</span><h1>This isn’t the right direction.</h1><Link to="/" className="send-button">Back to workspace</Link></section>;
}

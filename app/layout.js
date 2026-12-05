import './globals.css';
import Shell from './Shell';

export const metadata = {
  title: 'Apna Kiryana',
  description: 'Your neighbourhood shop, now on WhatsApp. Order by text, voice note, or a photo of your list.',
};

export default function RootLayout({ children }) {
  return (
    <html lang="en">
      <body>
        <Shell>{children}</Shell>
      </body>
    </html>
  );
}

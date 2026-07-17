import { Html, Head, Main, NextScript } from 'next/document';

export default function Document() {
  return (
    <Html lang="en">
      <Head>
        {/* Google Fonts — Inter */}
        <link rel="preconnect" href="https://fonts.googleapis.com" />
        <link rel="preconnect" href="https://fonts.gstatic.com" crossOrigin="anonymous" />
        <link
          href="https://fonts.googleapis.com/css2?family=Inter:wght@400;500;600;700&display=swap"
          rel="stylesheet"
        />

        {/* Meta */}
        <meta name="description" content="CoughWatch — AI-powered acoustic cough detection and health monitoring platform using deep learning on MFCC features" />
        <meta name="theme-color" content="#2563EB" />
        <meta name="application-name" content="CoughWatch" />
      </Head>
      <body>
        <Main />
        <NextScript />
      </body>
    </Html>
  );
}

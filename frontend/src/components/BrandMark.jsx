import React from 'react';

export function BrandMark({ className = 'h-8 w-8' }) {
  return <img src="/mark.svg" alt="" aria-hidden="true" className={className} />;
}

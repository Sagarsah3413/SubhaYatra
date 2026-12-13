import { describe, it, expect } from 'vitest';
import imageService from '../services/imageService';

const web = {
  url: 'https://upload.wikimedia.org/wikipedia/commons/thumb/a/ab/X.jpg/1600px-X.jpg',
  card_url: 'https://upload.wikimedia.org/wikipedia/commons/thumb/a/ab/X.jpg/800px-X.jpg',
};

describe('imageService web_image preference', () => {
  it('uses the Commons card image as the cover', () => {
    const item = { image_url: '/api/images/destinations/a/b.jpg', web_image: web };
    expect(imageService.getImageUrl(item)).toBe(web.card_url);
  });

  it('falls back to the local image without a web image', () => {
    const item = { image_url: 'https://cdn.example/x.jpg', web_image: null };
    expect(imageService.getImageUrl(item)).toBe('https://cdn.example/x.jpg');
  });

  it('puts the large Commons image first in the gallery, then local photos', () => {
    const item = { all_images: ['https://cdn.example/1.jpg', 'https://cdn.example/2.jpg'], web_image: web };
    expect(imageService.getAllImageUrls(item)).toEqual([
      web.url, 'https://cdn.example/1.jpg', 'https://cdn.example/2.jpg',
    ]);
  });
});

describe('imageService.resolveWebUrl', () => {
  it('prefixes same-origin web image paths with the API host', () => {
    expect(imageService.resolveWebUrl('/api/images/web/12-c.webp')).toMatch(/^https?:\/\/.+\/api\/images\/web\/12-c\.webp$/);
  });

  it('passes absolute URLs through and handles missing values', () => {
    expect(imageService.resolveWebUrl('https://upload.wikimedia.org/x.jpg')).toBe('https://upload.wikimedia.org/x.jpg');
    expect(imageService.resolveWebUrl(null)).toBeNull();
  });

  it('resolves a relative card_url when used as a cover', () => {
    const url = imageService.getImageUrl({ image_url: null, web_image: { card_url: '/api/images/web/3-c.webp' } });
    expect(url.endsWith('/api/images/web/3-c.webp')).toBe(true);
    expect(url.startsWith('/')).toBe(false);
  });
});

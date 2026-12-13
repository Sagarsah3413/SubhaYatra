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

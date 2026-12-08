// Test-only, loopback OCI registry and reproducible synthetic image fixture.
// Uses Tape's already-vendored libraries; the image contains a text file, not an application.
package main

import (
	"archive/tar"
	"bytes"
	"context"
	"fmt"
	"io"
	"log"
	"os"
	"time"

	"github.com/distribution/distribution/v3/configuration"
	"github.com/distribution/distribution/v3/registry"
	_ "github.com/distribution/distribution/v3/registry/storage/driver/inmemory"
	"github.com/google/go-containerregistry/pkg/name"
	v1 "github.com/google/go-containerregistry/pkg/v1"
	"github.com/google/go-containerregistry/pkg/v1/empty"
	"github.com/google/go-containerregistry/pkg/v1/mutate"
	"github.com/google/go-containerregistry/pkg/v1/remote"
	"github.com/google/go-containerregistry/pkg/v1/tarball"
	"github.com/google/go-containerregistry/pkg/v1/types"
)

func run() error {
	if len(os.Args) != 2 {
		return fmt.Errorf("usage: fixture serve|seed")
	}
	switch os.Args[1] {
	case "serve":
		cfg := &configuration.Configuration{Storage: configuration.Storage{
			"inmemory":    configuration.Parameters{},
			"maintenance": configuration.Parameters{"uploadpurging": map[interface{}]interface{}{"enabled": false}},
		}}
		cfg.HTTP.Addr = "127.0.0.1:5000"
		r, err := registry.NewRegistry(context.Background(), cfg)
		if err != nil {
			return err
		}
		return r.ListenAndServe()
	case "seed":
		data := []byte("Tape local OCI test fixture (not a runnable application)\n")
		var buf bytes.Buffer
		tw := tar.NewWriter(&buf)
		if err := tw.WriteHeader(&tar.Header{Name: "fixture.txt", Mode: 0644, Size: int64(len(data)), ModTime: time.Unix(0, 0)}); err != nil {
			return err
		}
		if _, err := tw.Write(data); err != nil {
			return err
		}
		if err := tw.Close(); err != nil {
			return err
		}
		layer, err := tarball.LayerFromOpener(func() (io.ReadCloser, error) { return io.NopCloser(bytes.NewReader(buf.Bytes())), nil })
		if err != nil {
			return err
		}
		img, err := mutate.AppendLayers(empty.Image, layer)
		if err != nil {
			return err
		}
		cf, err := img.ConfigFile()
		if err != nil {
			return err
		}
		cf.OS = "linux"
		cf.Architecture = "amd64"
		cf.Created = v1.Time{Time: time.Unix(0, 0)}
		img, err = mutate.ConfigFile(img, cf)
		if err != nil {
			return err
		}
		img = mutate.MediaType(img, types.OCIManifestSchema1)
		img = mutate.ConfigMediaType(img, types.OCIConfigJSON)
		ref, err := name.NewTag("localhost:5000/tape-fixture:demo", name.Insecure)
		if err != nil {
			return err
		}
		if err = remote.Write(ref, img); err != nil {
			return err
		}
		d, err := img.Digest()
		if err != nil {
			return err
		}
		fmt.Printf("Fixture real almacenado: %s@%s\n", ref, d)
		return nil
	default:
		return fmt.Errorf("unknown mode")
	}
}
func main() {
	if err := run(); err != nil {
		log.Fatal(err)
	}
}
